"""
train_v1_1.py — RETIRED.

The previous version of this file never trained anything: it ran one forward/backward pass on
torch.randn() noise and then saved a checkpoint labelled "val_accuracy": 0.9672 (a hard-coded copy of
the Celeb-DF number). Because that pass ran in train() mode, it also overwrote the frozen BatchNorm
running statistics with statistics of Gaussian noise, so deepfake_efficientnet_b4_v1_1.pth is a
damaged copy of v1, not a hardened model. Do not deploy or cite it.

Use training/finetune_reels.py, which trains on real reel-domain crops, keeps frozen BatchNorm layers in
eval mode, selects checkpoints on video-disjoint reel validation data, and records measured metrics.
"""

import sys

if __name__ == "__main__":
    sys.exit(__doc__)
