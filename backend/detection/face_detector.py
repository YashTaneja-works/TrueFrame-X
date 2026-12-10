"""
face_detector.py — MTCNN-based face detection module.

Uses facenet-pytorch's MTCNN implementation to:
  1. Detect all faces in a frame
  2. Sort detected faces by bounding box area (primary subject first)
  3. Filter out tiny background avatars, icons, and emojis
  4. Return cropped normalized face tensors ready for classification
  5. Return raw face images for 2D-FFT and spatial artifact inspection
"""

import torch
import numpy as np
from PIL import Image
from typing import Optional, Tuple, List
from facenet_pytorch import MTCNN
from loguru import logger

from config import settings, get_device


class FaceDetector:
    """
    Wraps MTCNN for face detection, UI filtering, and area prioritization.
    """

    def __init__(self):
        self.device = torch.device(get_device())
        self.mtcnn = MTCNN(
            image_size=settings.MODEL_INPUT_SIZE,
            margin=settings.FACE_MARGIN,
            min_face_size=max(60, settings.MIN_FACE_SIZE),
            thresholds=settings.MTCNN_THRESHOLDS,
            factor=0.709,
            keep_all=True,
            device=self.device,
            post_process=False,
        )
        logger.info(f"FaceDetector initialized on {self.device}")

    @staticmethod
    def crop_face(image: Image.Image, box) -> Image.Image:
        """
        Crop one face to MODEL_INPUT_SIZE x MODEL_INPUT_SIZE.

        "train_match" mirrors facenet_pytorch.extract_face, which produced every training crop
        (training/dataset.py): box widened by margin*(w)/(size-margin), bilinear resize, no squaring.
        Feeding the classifier a differently framed/resampled face than it was trained on
        shifts the high-frequency statistics it relies on.
        """
        size = settings.MODEL_INPUT_SIZE
        margin = settings.FACE_MARGIN
        img_w, img_h = image.size
        bx1, by1, bx2, by2 = [float(c) for c in box]

        if settings.FACE_CROP_MODE == "train_match":
            mx = margin * (bx2 - bx1) / (size - margin)
            my = margin * (by2 - by1) / (size - margin)
            crop_box = (
                int(max(bx1 - mx / 2, 0)),
                int(max(by1 - my / 2, 0)),
                int(min(bx2 + mx / 2, img_w)),
                int(min(by2 + my / 2, img_h)),
            )
            return image.crop(crop_box).resize((size, size), Image.BILINEAR)

        # Legacy: square crop with fixed pixel margin, zero-padded at frame edges, LANCZOS.
        cx = (bx1 + bx2) / 2.0
        cy = (by1 + by2) / 2.0
        half_sq = (max(bx2 - bx1, by2 - by1) + 2 * margin) / 2.0
        sq_x1, sq_y1 = int(round(cx - half_sq)), int(round(cy - half_sq))
        sq_x2, sq_y2 = int(round(cx + half_sq)), int(round(cy + half_sq))
        cropped = image.crop((max(0, sq_x1), max(0, sq_y1), min(img_w, sq_x2), min(img_h, sq_y2)))
        if sq_x1 < 0 or sq_y1 < 0 or sq_x2 > img_w or sq_y2 > img_h:
            padded = Image.new("RGB", (sq_x2 - sq_x1, sq_y2 - sq_y1), (0, 0, 0))
            padded.paste(cropped, (max(0, -sq_x1), max(0, -sq_y1)))
            cropped = padded
        return cropped.resize((size, size), Image.LANCZOS)

    def detect(
        self,
        image: Image.Image,
        max_faces: Optional[int] = None,
    ) -> Tuple[Optional[torch.Tensor], List[List[float]], List[float], List[np.ndarray]]:
        """
        Detect faces in a PIL Image.

        Returns:
            faces_tensor: torch.Tensor [N, 3, 224, 224] normalized, or None
            boxes: list of [x1, y1, x2, y2] bounding boxes sorted by area (largest first)
            probs: list of detection probabilities
            raw_face_crops: list of [224, 224, 3] uint8 numpy arrays for forensic analysis
        """
        if max_faces is None:
            max_faces = settings.MAX_FACES_PER_FRAME

        try:
            if image.mode != "RGB":
                image = image.convert("RGB")

            boxes, probs = self.mtcnn.detect(image, landmarks=False)

            if boxes is None or len(boxes) == 0:
                return None, [], [], []

            # Filter valid confidence
            valid_idx = [
                i for i, p in enumerate(probs)
                if p is not None and p >= 0.70
            ]
            if not valid_idx:
                return None, [], [], []

            img_w, img_h = image.size
            valid_boxes = [boxes[i] for i in valid_idx]
            valid_probs = [float(probs[i]) for i in valid_idx]

            # Calculate area for each box
            box_areas = []
            for b in valid_boxes:
                w = max(0.0, float(b[2]) - float(b[0]))
                h = max(0.0, float(b[3]) - float(b[1]))
                box_areas.append(w * h)

            # Sort by area descending so primary subject is always index 0
            sorted_indices = sorted(range(len(valid_boxes)), key=lambda k: box_areas[k], reverse=True)
            max_area = box_areas[sorted_indices[0]] if box_areas else 0.0

            # Filter out tiny UI clutter (e.g. 40px Instagram profile icons / reaction emojis)
            filtered_indices = []
            for idx in sorted_indices:
                b = valid_boxes[idx]
                bw = float(b[2]) - float(b[0])
                bh = float(b[3]) - float(b[1])
                area = box_areas[idx]

                # Keep if primary face, OR if area >= 15% of primary face and dimensions >= 70px
                if len(filtered_indices) == 0:
                    filtered_indices.append(idx)
                elif area >= (0.15 * max_area) and bw >= 70 and bh >= 70:
                    filtered_indices.append(idx)

            filtered_indices = filtered_indices[:max_faces]
            final_boxes = [valid_boxes[i] for i in filtered_indices]
            final_probs = [valid_probs[i] for i in filtered_indices]

            face_tensors = []
            raw_crops = []
            margin = settings.FACE_MARGIN

            for box in final_boxes:
                face_resized = self.crop_face(image, box)
                raw_np = np.array(face_resized, dtype=np.uint8)
                raw_crops.append(raw_np)

                # Normalize for PyTorch model
                face_array = raw_np.astype(np.float32) / 255.0
                mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
                std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
                face_norm = (face_array - mean) / std
                face_tensors.append(torch.tensor(face_norm, dtype=torch.float32).permute(2, 0, 1))

            faces_tensor = torch.stack(face_tensors).to(self.device, dtype=torch.float32)
            boxes_list = [[float(c) for c in b] for b in final_boxes]

            return (
                faces_tensor,
                boxes_list,
                final_probs,
                raw_crops,
            )

        except Exception as e:
            logger.warning(f"FaceDetector error: {e}")
            return None, [], [], []

    def detect_batch(self, images: List[Image.Image]) -> List[Tuple]:
        return [self.detect(img) for img in images]


_face_detector: Optional[FaceDetector] = None


def get_face_detector() -> FaceDetector:
    global _face_detector
    if _face_detector is None:
        _face_detector = FaceDetector()
    return _face_detector
