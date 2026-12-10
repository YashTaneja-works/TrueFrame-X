"""
dataset.py — PyTorch Dataset for Celeb-DF v2.

Pipeline:
  1. Load video file list (real vs fake)
  2. Extract frames using OpenCV (every Nth frame)
  3. Detect and crop faces (MTCNN)
  4. Save cropped faces to cache directory
  5. Serve (image, label) pairs for training

Frame extraction cache avoids re-processing on each epoch.
"""

import os
import cv2
import json
import random
import numpy as np
from pathlib import Path
from typing import Callable, Optional
from PIL import Image

import torch
from torch.utils.data import Dataset
import albumentations as A
from albumentations.pytorch import ToTensorV2
from loguru import logger
from tqdm import tqdm


# ── Augmentation Pipelines ────────────────────────────────────────────────────

def get_train_transforms(image_size: int = 224) -> A.Compose:
    """Strong augmentation for training generalization."""
    return A.Compose([
        A.RandomResizedCrop(size=(image_size, image_size), scale=(0.8, 1.0)),
        A.HorizontalFlip(p=0.5),
        A.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2, hue=0.1, p=0.5),
        A.GaussNoise(p=0.3),
        A.GaussianBlur(blur_limit=(1, 3), p=0.2),
        A.ImageCompression(quality_range=(60, 100), p=0.4),
        A.Rotate(limit=10, p=0.3),
        A.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ToTensorV2(),
    ])


def get_val_transforms(image_size: int = 224) -> A.Compose:
    """Minimal preprocessing for validation/test."""
    return A.Compose([
        A.Resize(height=image_size, width=image_size),
        A.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ToTensorV2(),
    ])


# ── Frame Extractor ───────────────────────────────────────────────────────────

class FrameExtractor:
    """Extracts and caches face crops from Celeb-DF v2 videos."""

    def __init__(
        self,
        dataset_path: Path,
        cache_dir: Path,
        frames_per_video: int = 30,
        face_size: int = 224,
        face_margin: int = 20,
    ):
        self.dataset_path = dataset_path
        self.cache_dir = cache_dir
        self.frames_per_video = frames_per_video
        self.face_size = face_size
        self.face_margin = face_margin

        self.cache_dir.mkdir(parents=True, exist_ok=True)

        # Lazy import MTCNN to avoid loading at module level
        from facenet_pytorch import MTCNN
        import torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.mtcnn = MTCNN(
            image_size=face_size,
            margin=face_margin,
            min_face_size=60,
            keep_all=False,
            device=self.device,
            post_process=False,
        )

    def extract_video_frames(self, video_path: Path) -> list[np.ndarray]:
        """Sample `frames_per_video` evenly spaced frames from a video."""
        cap = cv2.VideoCapture(str(video_path))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total_frames <= 0:
            cap.release()
            return []

        frame_indices = np.linspace(0, total_frames - 1, self.frames_per_video, dtype=int)
        frames = []
        for idx in frame_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ret, frame = cap.read()
            if ret:
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                frames.append(frame_rgb)
        cap.release()
        return frames

    def extract_face(self, frame_rgb: np.ndarray) -> Optional[np.ndarray]:
        """Detect and crop the largest face from a frame."""
        pil_img = Image.fromarray(frame_rgb)
        try:
            face_tensor = self.mtcnn(pil_img)  # [3, H, W] or None
            if face_tensor is not None:
                face_np = face_tensor.permute(1, 2, 0).numpy()
                face_np = np.clip(face_np, 0, 255).astype(np.uint8)
                return face_np
        except Exception:
            pass
        return None

    def process_dataset(self) -> dict:
        """
        Process entire Celeb-DF v2 dataset.
        Extracts faces and saves to cache.
        Returns manifest of (image_path, label) pairs.
        """
        manifest_path = self.cache_dir / "manifest.json"
        if manifest_path.exists():
            logger.info(f"Loading existing cache manifest from {manifest_path}")
            with open(manifest_path) as f:
                return json.load(f)

        logger.info("Extracting faces from Celeb-DF v2 dataset (first time only)...")
        manifest = {"real": [], "fake": []}

        configs = [
            (self.dataset_path / "Celeb-real", "real"),
            (self.dataset_path / "YouTube-real", "real"),
            (self.dataset_path / "Celeb-synthesis", "fake"),
        ]

        for video_dir, label in configs:
            if not video_dir.exists():
                logger.warning(f"Missing directory: {video_dir}")
                continue

            videos = list(video_dir.glob("*.mp4")) + list(video_dir.glob("*.avi"))
            logger.info(f"Processing {len(videos)} {label} videos from {video_dir.name}")

            out_dir = self.cache_dir / label
            out_dir.mkdir(exist_ok=True)

            for video_path in tqdm(videos, desc=f"{label}/{video_dir.name}"):
                frames = self.extract_video_frames(video_path)
                for i, frame in enumerate(frames):
                    face = self.extract_face(frame)
                    if face is not None:
                        out_path = out_dir / f"{video_path.stem}_f{i:03d}.jpg"
                        cv2.imwrite(
                            str(out_path),
                            cv2.cvtColor(face, cv2.COLOR_RGB2BGR),
                            [cv2.IMWRITE_JPEG_QUALITY, 95],
                        )
                        manifest[label].append(str(out_path))

        # Save manifest
        with open(manifest_path, "w") as f:
            json.dump(manifest, f)

        logger.info(
            f"Extraction complete: {len(manifest['real'])} real, "
            f"{len(manifest['fake'])} fake faces cached."
        )
        return manifest


# ── PyTorch Dataset ───────────────────────────────────────────────────────────

class CelebDFDataset(Dataset):
    """
    PyTorch Dataset for Celeb-DF v2 face crops.

    Labels:
      0 → REAL
      1 → DEEPFAKE (fake)
    """

    def __init__(
        self,
        manifest: dict,
        split: str = "train",           # "train" | "val" | "test"
        transform: Optional[A.Compose] = None,
        test_video_list: Optional[Path] = None,
        seed: int = 42,
    ):
        self.split = split
        self.transform = transform

        real_paths = manifest.get("real", [])
        fake_paths = manifest.get("fake", [])

        # Use official test split if available
        if test_video_list and test_video_list.exists():
            real_paths, fake_paths = self._apply_official_split(
                real_paths, fake_paths, test_video_list, split
            )
        else:
            real_paths, fake_paths = self._random_split(
                real_paths, fake_paths, split, seed
            )

        self.samples = (
            [(p, 0) for p in real_paths] +
            [(p, 1) for p in fake_paths]
        )
        random.shuffle(self.samples)

        logger.info(
            f"CelebDFDataset [{split}]: "
            f"{len(real_paths)} real, {len(fake_paths)} fake "
            f"| Total: {len(self.samples)}"
        )

    def _random_split(self, real, fake, split, seed):
        rng = random.Random(seed)
        def split_list(lst):
            rng.shuffle(lst)
            n = len(lst)
            n_train = int(n * 0.70)
            n_val = int(n * 0.15)
            if split == "train":
                return lst[:n_train]
            elif split == "val":
                return lst[n_train:n_train + n_val]
            else:
                return lst[n_train + n_val:]
        return split_list(real), split_list(fake)

    def _apply_official_split(self, real, fake, test_list_path, split):
        """Use List_of_testing_videos.txt to determine test set."""
        with open(test_list_path) as f:
            test_names = {line.strip().split("/")[-1].split(".")[0]
                         for line in f if line.strip()}

        def belongs_to_test(path: str) -> bool:
            name = Path(path).stem
            # Face crops are named like: videoname_fNNN
            video_name = "_".join(name.split("_")[:-1])
            return video_name in test_names

        if split == "test":
            real_out = [p for p in real if belongs_to_test(p)]
            fake_out = [p for p in fake if belongs_to_test(p)]
        else:
            train_real = [p for p in real if not belongs_to_test(p)]
            train_fake = [p for p in fake if not belongs_to_test(p)]
            n_val_r = max(1, int(len(train_real) * 0.15))
            n_val_f = max(1, int(len(train_fake) * 0.15))
            if split == "val":
                real_out = train_real[:n_val_r]
                fake_out = train_fake[:n_val_f]
            else:
                real_out = train_real[n_val_r:]
                fake_out = train_fake[n_val_f:]

        return real_out, fake_out

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int):
        img_path, label = self.samples[idx]
        try:
            image = cv2.imread(img_path)
            image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        except Exception:
            # Return black image on failure
            image = np.zeros((224, 224, 3), dtype=np.uint8)
            label = 0

        if self.transform:
            augmented = self.transform(image=image)
            image = augmented["image"]
        else:
            image = torch.tensor(image).permute(2, 0, 1).float() / 255.0

        return image, torch.tensor(label, dtype=torch.float32)
