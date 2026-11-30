#!/usr/bin/env python3
"""
Independent failure verification module for Day 16 — Track A (Person 1).

Target failure definition (protocol.target_failure):
  - Small person: ground-truth `person` box with `iscrowd == 0` and height < 32 px.
  - Missed (False Negative): no predicted `person` box from the target detector
    has both `score >= 0.30` and `IoU >= 0.50` with that small GT person box.
  - Image verified = True iff the image has at least 1 missed small person.

Pure Python (no heavy dependencies) so it can be unit-tested and reused in both
Phase 2 (`dev` -> seed_error_ids) and Phase 3 (`pool` -> evidence/selected.csv).
"""

from __future__ import annotations

from typing import Any


def xywh_to_xyxy(bbox_xywh: list[float] | tuple[float, ...]) -> list[float]:
    """Convert [x, y, w, h] to [x1, y1, x2, y2]."""
    x, y, w, h = bbox_xywh
    return [float(x), float(y), float(x + w), float(y + h)]


def compute_iou_xyxy(box_a: list[float], box_b: list[float]) -> float:
    """Compute Intersection over Union (IoU) between two [x1, y1, x2, y2] boxes."""
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b

    inter_x1 = max(ax1, bx1)
    inter_y1 = max(ay1, by1)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)

    inter_w = max(0.0, inter_x2 - inter_x1)
    inter_h = max(0.0, inter_y2 - inter_y1)
    inter_area = inter_w * inter_h

    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter_area

    if union <= 0.0:
        return 0.0
    return inter_area / union


def _extract_detections(preds: dict[str, Any] | list[dict[str, Any]]) -> list[dict[str, Any]]:
    if isinstance(preds, dict):
        return preds.get("detections", [])
    return list(preds)


def _extract_gt_annotations(gt: dict[str, Any] | list[dict[str, Any]]) -> list[dict[str, Any]]:
    if isinstance(gt, dict):
        return gt.get("person_annotations", [])
    return list(gt)


def verify_failure(
    preds: dict[str, Any] | list[dict[str, Any]],
    gt: dict[str, Any] | list[dict[str, Any]],
    score_thresh: float = 0.30,
    iou_thresh: float = 0.50,
    max_person_height: float = 32.0,
) -> dict[str, Any]:
    """
    Verify whether an image contains at least one missed small person.

    Args:
        preds: Sample prediction dict (`{"detections": [...]}`) or list of detection dicts
               with keys `score` and `bbox_xyxy` (or `bbox_xywh`).
        gt:    Sample GT dict (`{"person_annotations": [...]}`) or list of GT annotation dicts
               with keys `bbox_xywh`, `iscrowd`, and optional `ann_id`.
        score_thresh: Minimum confidence score for a prediction to count as detected (default 0.30).
        iou_thresh:   Minimum IoU for a prediction to match a GT box (default 0.50).
        max_person_height: Strict upper bound in pixels for a "small person" (default 32.0).

    Returns:
        Dict with `verified` (bool) and detailed match/miss diagnostics.
    """
    detections = _extract_detections(preds)
    gt_anns = _extract_gt_annotations(gt)

    valid_pred_boxes: list[tuple[float, list[float]]] = []
    for det in detections:
        score = float(det.get("score", 0.0))
        if score < score_thresh:
            continue
        if "bbox_xyxy" in det:
            pbox = [float(v) for v in det["bbox_xyxy"]]
        else:
            pbox = xywh_to_xyxy(det["bbox_xywh"])
        valid_pred_boxes.append((score, pbox))

    small_gt_anns = [
        ann
        for ann in gt_anns
        if int(ann.get("iscrowd", 0)) == 0 and float(ann["bbox_xywh"][3]) < max_person_height
    ]

    missed_gt_boxes: list[dict[str, Any]] = []
    matched_gt_boxes: list[dict[str, Any]] = []

    for ann in small_gt_anns:
        gt_xywh = [float(v) for v in ann["bbox_xywh"]]
        gt_xyxy = xywh_to_xyxy(gt_xywh)

        best_iou = 0.0
        best_score = 0.0
        for pscore, pbox in valid_pred_boxes:
            iou = compute_iou_xyxy(gt_xyxy, pbox)
            if iou > best_iou:
                best_iou = iou
                best_score = pscore

        record = {
            "ann_id": ann.get("ann_id"),
            "bbox_xywh": [round(v, 2) for v in gt_xywh],
            "bbox_xyxy": [round(v, 2) for v in gt_xyxy],
            "height_px": round(gt_xywh[3], 2),
            "area_px2": round(float(ann.get("area", gt_xywh[2] * gt_xywh[3])), 2),
            "best_pred_iou": round(best_iou, 4),
            "best_pred_score": round(best_score, 4),
        }

        if best_iou >= iou_thresh:
            matched_gt_boxes.append(record)
        else:
            missed_gt_boxes.append(record)

    return {
        "verified": len(missed_gt_boxes) > 0,
        "num_gt_persons": len(gt_anns),
        "num_small_gt_persons": len(small_gt_anns),
        "num_missed_small_persons": len(missed_gt_boxes),
        "num_matched_small_persons": len(matched_gt_boxes),
        "num_preds_above_thresh": len(valid_pred_boxes),
        "missed_gt_boxes": missed_gt_boxes,
        "matched_gt_boxes": matched_gt_boxes,
    }


if __name__ == "__main__":
    # Quick built-in self-test
    sample_gt = [
        {"ann_id": 1, "bbox_xywh": [10, 10, 15, 25], "area": 375, "iscrowd": 0},  # small (h=25)
        {"ann_id": 2, "bbox_xywh": [50, 50, 40, 80], "area": 3200, "iscrowd": 0}, # large (h=80)
    ]
    # Case 1: no predictions -> missed small person -> verified=True
    r1 = verify_failure([], sample_gt)
    assert r1["verified"] is True and r1["num_missed_small_persons"] == 1

    # Case 2: exact match with score 0.29 (< 0.30) -> still missed -> verified=True
    r2 = verify_failure([{"score": 0.29, "bbox_xyxy": [10, 10, 25, 35]}], sample_gt)
    assert r2["verified"] is True

    # Case 3: exact match with score 0.30 and IoU=1.0 -> detected -> verified=False
    r3 = verify_failure([{"score": 0.30, "bbox_xyxy": [10, 10, 25, 35]}], sample_gt)
    assert r3["verified"] is False and r3["num_matched_small_persons"] == 1

    print("[OK] verify_failure self-tests passed.")
