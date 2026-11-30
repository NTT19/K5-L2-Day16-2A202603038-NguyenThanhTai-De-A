#!/usr/bin/env python3
"""
Reusable model utilities for Track A (Person 2 — Research, Algorithm & Error Analysis):
  1. Target detector: torchvision ssdlite320_mobilenet_v3_large (COCO_V1 weights)
  2. Feature embedder: torchvision resnet18 (DEFAULT/IMAGENET1K_V1 weights, 512-D L2-normalized)
  3. Cosine similarity scoring (max cosine similarity against seed error embeddings)
  4. Safe image fetcher from A/data_manifest.csv (never reads locked pool GT)
"""

from __future__ import annotations

import csv
import urllib.request
from pathlib import Path
from typing import Iterable, Sequence

import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image
from torchvision.models import ResNet18_Weights, resnet18
from torchvision.models.detection import (
    SSDLite320_MobileNet_V3_Large_Weights,
    ssdlite320_mobilenet_v3_large,
)


def load_manifest_rows(
    manifest_path: Path,
    roles: Sequence[str] = ("dev",),
    limit: int | None = None,
) -> list[dict[str, str]]:
    """Read rows from A/data_manifest.csv filtered by role."""
    role_set = set(roles)
    rows: list[dict[str, str]] = []
    with open(manifest_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("role") in role_set:
                rows.append(row)
                if limit is not None and len(rows) >= limit:
                    break
    return rows


def ensure_images_for_rows(
    rows: Iterable[dict[str, str]],
    out_root: Path = Path("data_local/images"),
    timeout: int = 30,
) -> list[tuple[str, Path]]:
    """
    Ensure each manifest row has its image downloaded locally at:
      <out_root>/<role>/<sample_id>.jpg
    Returns list of (sample_id, local_path).
    """
    results: list[tuple[str, Path]] = []
    for row in rows:
        sample_id = row["sample_id"]
        role = row["role"]
        url = row["source_url"]
        dest = out_root / role / f"{sample_id}.jpg"
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists() or dest.stat().st_size == 0:
            req = urllib.request.Request(url, headers={"User-Agent": "Day16-TrackA-Lab/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp, open(dest, "wb") as f:
                while True:
                    chunk = resp.read(1024 * 256)
                    if not chunk:
                        break
                    f.write(chunk)
        results.append((sample_id, dest))
    return results


def load_ssdlite320(device: str = "cpu"):
    """
    Load pretrained ssdlite320_mobilenet_v3_large (COCO_V1) in eval mode.
    Returns (model, preprocess, person_label_id).
    """
    weights = SSDLite320_MobileNet_V3_Large_Weights.COCO_V1
    model = ssdlite320_mobilenet_v3_large(weights=weights)
    model.to(device)
    model.eval()
    preprocess = weights.transforms()
    categories = weights.meta.get("categories", [])
    person_label_id = categories.index("person") if "person" in categories else 1
    return model, preprocess, person_label_id


@torch.inference_mode()
def run_ssdlite320(
    model: nn.Module,
    preprocess,
    items: Sequence[tuple[str, Path]],
    person_label_id: int = 1,
    person_only: bool = True,
    min_score: float = 0.05,
    device: str = "cpu",
) -> dict[str, dict]:
    """
    Run SSDlite320 inference on a sequence of (sample_id, image_path).

    Note: We keep min_score=0.05 by default so the same predictions support both:
      - Primary verification at score >= 0.30, IoU >= 0.50
      - Bonus method (low-confidence small person boxes in [0.05, 0.30))
    """
    outputs: dict[str, dict] = {}
    for sample_id, img_path in items:
        with Image.open(img_path) as im:
            im_rgb = im.convert("RGB")
            width, height = im_rgb.size
            tensor = preprocess(im_rgb).to(device)

        pred = model([tensor])[0]
        boxes = pred["boxes"].detach().cpu()
        scores = pred["scores"].detach().cpu()
        labels = pred["labels"].detach().cpu()

        keep = scores >= min_score
        if person_only:
            keep = keep & (labels == person_label_id)

        boxes = boxes[keep]
        scores = scores[keep]
        labels = labels[keep]

        detections = []
        for box, score, label in zip(boxes.tolist(), scores.tolist(), labels.tolist()):
            x1, y1, x2, y2 = box
            w = max(0.0, x2 - x1)
            h = max(0.0, y2 - y1)
            detections.append(
                {
                    "label": int(label),
                    "score": round(float(score), 6),
                    "bbox_xyxy": [round(x1, 2), round(y1, 2), round(x2, 2), round(y2, 2)],
                    "bbox_xywh": [round(x1, 2), round(y1, 2), round(w, 2), round(h, 2)],
                }
            )

        outputs[sample_id] = {
            "sample_id": sample_id,
            "width": width,
            "height": height,
            "detections": detections,
        }
    return outputs


def load_resnet18_embedder(device: str = "cpu"):
    """
    Load pretrained ResNet18 (IMAGENET1K_V1 / DEFAULT) with classification head removed,
    producing 512-dimensional global-average-pooled embeddings.
    """
    weights = ResNet18_Weights.DEFAULT
    model = resnet18(weights=weights)
    model.fc = nn.Identity()
    model.to(device)
    model.eval()
    preprocess = weights.transforms()
    return model, preprocess


@torch.inference_mode()
def extract_resnet18_embeddings(
    model: nn.Module,
    preprocess,
    items: Sequence[tuple[str, Path]],
    batch_size: int = 16,
    l2_normalize: bool = True,
    device: str = "cpu",
) -> tuple[list[str], torch.Tensor]:
    """
    Extract (N, 512) float32 embeddings for (sample_id, image_path) items.
    When l2_normalize=True, each row has unit L2 norm so dot product == cosine similarity.
    """
    sample_ids: list[str] = []
    chunks: list[torch.Tensor] = []

    for start in range(0, len(items), batch_size):
        batch_items = items[start : start + batch_size]
        tensors = []
        for sample_id, img_path in batch_items:
            with Image.open(img_path) as im:
                im_rgb = im.convert("RGB")
                tensors.append(preprocess(im_rgb))
            sample_ids.append(sample_id)

        batch_tensor = torch.stack(tensors, dim=0).to(device)
        feats = model(batch_tensor).detach().cpu().float()
        if l2_normalize:
            feats = F.normalize(feats, p=2, dim=1)
        chunks.append(feats)

    if not chunks:
        return [], torch.empty((0, 512), dtype=torch.float32)

    return sample_ids, torch.cat(chunks, dim=0)


def max_cosine_similarity(seed_embs: torch.Tensor, pool_embs: torch.Tensor) -> torch.Tensor:
    """
    Compute s(x) = max_{e in E_seed} cos(phi(x), phi(e)) for each pool embedding x.
    Assumes seed_embs (M, D) and pool_embs (N, D) are L2-normalized.
    """
    if seed_embs.ndim != 2 or pool_embs.ndim != 2:
        raise ValueError("seed_embs and pool_embs must be 2D tensors")
    if seed_embs.shape[0] == 0:
        raise ValueError("seed_embs must contain at least one seed embedding")
    sim_matrix = pool_embs @ seed_embs.T  # (N, M)
    return sim_matrix.max(dim=1).values
