"""
download_dataset.py — Instructions and helper for downloading Celeb-DF v2.

Celeb-DF v2 requires a manual form submission to receive the download link.
This script validates dataset structure and prepares it for training.

Dataset:
  Li, Y. et al., "Celeb-DF: A Large-Scale Challenging Dataset for DeepFake
  Forensics," CVPR 2020.
  Official: https://github.com/yuezunli/celeb-deepfakeforensics
"""

import os
import sys
import shutil
from pathlib import Path


DATASET_STRUCTURE = {
    "Celeb-real": "Real celebrity videos",
    "Celeb-synthesis": "Deepfake videos (synthesized from real celeb videos)",
    "YouTube-real": "Additional real videos from YouTube",
    "List_of_testing_videos.txt": "Official test set split",
}

EXPECTED_COUNTS = {
    "Celeb-real": 590,
    "Celeb-synthesis": 590,
    "YouTube-real": 300,
}


def print_download_instructions():
    print("""
╔══════════════════════════════════════════════════════════════════╗
║           CELEB-DF v2 DATASET — DOWNLOAD INSTRUCTIONS           ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  1. Go to the official Celeb-DF v2 GitHub repository:           ║
║     https://github.com/yuezunli/celeb-deepfakeforensics         ║
║                                                                  ║
║  2. Fill the Google Form to request download access:            ║
║     (Link is in the README of that repository)                  ║
║                                                                  ║
║  3. You will receive a Google Drive link to download:           ║
║     - Celeb-DF-v2.zip (~2.5 GB)                                 ║
║                                                                  ║
║  4. Extract the zip into:                                        ║
║     <project_root>\\datasets\\Celeb-DF-v2\\                         ║
║                                                                  ║
║  Expected folder structure after extraction:                     ║
║    datasets/                                                     ║
║    └── Celeb-DF-v2/                                              ║
║        ├── Celeb-real/          (590 videos)                    ║
║        ├── Celeb-synthesis/     (590 videos)                    ║
║        ├── YouTube-real/        (300 videos)                    ║
║        └── List_of_testing_videos.txt                           ║
║                                                                  ║
║  5. After extraction, run this script again to validate:        ║
║     python training/download_dataset.py --validate              ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
""")


def validate_dataset(dataset_path: Path) -> bool:
    """
    Validate the Celeb-DF v2 dataset structure.
    Returns True if the dataset appears complete.
    """
    print(f"\nValidating dataset at: {dataset_path}\n")

    if not dataset_path.exists():
        print(f"❌ Dataset directory not found: {dataset_path}")
        return False

    all_ok = True
    for folder_name, expected_count in EXPECTED_COUNTS.items():
        folder_path = dataset_path / folder_name
        if not folder_path.exists():
            print(f"❌ Missing: {folder_name}/")
            all_ok = False
            continue

        # Count video files
        videos = list(folder_path.glob("*.mp4")) + list(folder_path.glob("*.avi"))
        actual = len(videos)
        status = "✅" if actual >= expected_count * 0.9 else "⚠️"  # 90% threshold
        print(f"{status} {folder_name}/: {actual}/{expected_count} videos")
        if actual < expected_count * 0.9:
            all_ok = False

    # Check test list
    test_file = dataset_path / "List_of_testing_videos.txt"
    if test_file.exists():
        with open(test_file) as f:
            n_test = len(f.readlines())
        print(f"✅ List_of_testing_videos.txt: {n_test} entries")
    else:
        print(f"⚠️  List_of_testing_videos.txt not found (will use random split)")

    if all_ok:
        print("\n✅ Dataset validation PASSED. Ready for training!")
    else:
        print("\n❌ Dataset validation FAILED. Please re-download or check extraction.")

    return all_ok


def count_total_videos(dataset_path: Path) -> dict:
    """Count real vs fake videos."""
    real_dirs = ["Celeb-real", "YouTube-real"]
    fake_dirs = ["Celeb-synthesis"]

    real_count = 0
    fake_count = 0

    for d in real_dirs:
        p = dataset_path / d
        if p.exists():
            real_count += len(list(p.glob("*.mp4")) + list(p.glob("*.avi")))

    for d in fake_dirs:
        p = dataset_path / d
        if p.exists():
            fake_count += len(list(p.glob("*.mp4")) + list(p.glob("*.avi")))

    return {
        "real": real_count,
        "fake": fake_count,
        "total": real_count + fake_count,
    }


if __name__ == "__main__":
    import argparse

    BASE_DIR = Path(__file__).resolve().parent.parent.parent
    DATASET_PATH = BASE_DIR / "datasets" / "Celeb-DF-v2"

    parser = argparse.ArgumentParser(description="Celeb-DF v2 dataset manager")
    parser.add_argument("--validate", action="store_true", help="Validate dataset structure")
    parser.add_argument("--info", action="store_true", help="Show download instructions")
    args = parser.parse_args()

    if args.validate:
        ok = validate_dataset(DATASET_PATH)
        if ok:
            counts = count_total_videos(DATASET_PATH)
            print(f"\nDataset summary:")
            print(f"  Real videos: {counts['real']}")
            print(f"  Fake videos: {counts['fake']}")
            print(f"  Total: {counts['total']}")
        sys.exit(0 if ok else 1)
    else:
        print_download_instructions()
        print(f"Current dataset path: {DATASET_PATH}")
        if DATASET_PATH.exists():
            validate_dataset(DATASET_PATH)
        else:
            print("Dataset not yet downloaded. Please follow the instructions above.")
