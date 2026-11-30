#!/usr/bin/env python3
"""
Phase 2 (Person 1) — Run Target Detector (SSDlite320) & Failure Verification on DEV ONLY.

Produces:
  - work/dev_ssdlite_preds.json  (SSDlite320 person predictions on dev, min_score=0.05)
  - work/dev_verification.json   (per-image verification details at score>=0.30, IoU>=0.50, h<32px)
  - work/seed_error_ids.json     (clean seed_error_ids list for Person 2's ResNet18 similarity search)

Strictly NEVER touches `pool` images or `locked/pool_gt_LOCKED.json`.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from models import ensure_images_for_rows, load_manifest_rows, load_ssdlite320, run_ssdlite320
from verify import verify_failure


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify small-person misses on DEV split only")
    parser.add_argument("--score-thresh", type=float, default=0.30)
    parser.add_argument("--iou-thresh", type=float, default=0.50)
    parser.add_argument("--max-height", type=float, default=32.0)
    parser.add_argument("--min-save-score", type=float, default=0.05)
    parser.add_argument("--device", type=str, default="cpu")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    manifest_path = repo_root / "A" / "data_manifest.csv"
    dev_gt_path = repo_root / "work" / "dev_gt.json"
    work_dir = repo_root / "work"
    work_dir.mkdir(parents=True, exist_ok=True)

    dev_rows = load_manifest_rows(manifest_path, roles=("dev",))
    with open(dev_gt_path, "r", encoding="utf-8") as f:
        dev_gt = json.load(f)

    assert len(dev_rows) == len(dev_gt), (
        f"Manifest dev count ({len(dev_rows)}) != dev_gt count ({len(dev_gt)})"
    )

    items = ensure_images_for_rows(dev_rows, out_root=repo_root / "data_local" / "images")

    t0 = time.perf_counter()
    model, preprocess, person_label_id = load_ssdlite320(device=args.device)
    t_load = time.perf_counter() - t0

    t1 = time.perf_counter()
    dev_preds = run_ssdlite320(
        model=model,
        preprocess=preprocess,
        items=items,
        person_label_id=person_label_id,
        person_only=True,
        min_score=args.min_save_score,
        device=args.device,
    )
    t_infer = time.perf_counter() - t1

    preds_out_path = work_dir / "dev_ssdlite_preds.json"
    with open(preds_out_path, "w", encoding="utf-8") as f:
        json.dump(dev_preds, f, indent=2, ensure_ascii=False)

    per_image_results: dict[str, dict] = {}
    seed_error_ids: list[str] = []
    small_person_image_ids: list[str] = []

    for row in dev_rows:
        sid = row["sample_id"]
        res = verify_failure(
            preds=dev_preds[sid],
            gt=dev_gt[sid],
            score_thresh=args.score_thresh,
            iou_thresh=args.iou_thresh,
            max_person_height=args.max_height,
        )
        per_image_results[sid] = res
        if res["num_small_gt_persons"] > 0:
            small_person_image_ids.append(sid)
        if res["verified"]:
            seed_error_ids.append(sid)

    summary = {
        "split": "dev",
        "detector": "torchvision.models.detection.ssdlite320_mobilenet_v3_large (COCO_V1)",
        "protocol": {
            "score_thresh": args.score_thresh,
            "iou_thresh": args.iou_thresh,
            "max_person_height_px": args.max_height,
            "iscrowd_excluded": True,
        },
        "timing_sec": {
            "model_load": round(t_load, 3),
            "dev_infer": round(t_infer, 3),
        },
        "counts": {
            "num_dev_images": len(dev_rows),
            "num_images_with_small_person": len(small_person_image_ids),
            "num_verified_failure_images": len(seed_error_ids),
            "total_small_gt_persons": sum(r["num_small_gt_persons"] for r in per_image_results.values()),
            "total_missed_small_persons": sum(r["num_missed_small_persons"] for r in per_image_results.values()),
        },
        "seed_error_ids": seed_error_ids,
        "results": per_image_results,
    }

    verify_out_path = work_dir / "dev_verification.json"
    with open(verify_out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    seed_out_path = work_dir / "seed_error_ids.json"
    seed_payload = {
        "split": "dev",
        "detector": "ssdlite320_mobilenet_v3_large (COCO_V1)",
        "score_thresh": args.score_thresh,
        "iou_thresh": args.iou_thresh,
        "max_person_height_px": args.max_height,
        "num_dev_images": len(dev_rows),
        "num_seed_errors": len(seed_error_ids),
        "seed_error_ids": seed_error_ids,
    }
    with open(seed_out_path, "w", encoding="utf-8") as f:
        json.dump(seed_payload, f, indent=2, ensure_ascii=False)

    print("=== DEV VERIFICATION COMPLETE ===")
    print(f"Detector load : {t_load:.2f}s | DEV inference (40 imgs): {t_infer:.2f}s")
    print(f"DEV images with small person (h < {args.max_height:.0f} px) : {len(small_person_image_ids)}/{len(dev_rows)}")
    print(f"DEV verified failure images (seed_error_ids) : {len(seed_error_ids)}/{len(dev_rows)}")
    print(f"Total missed small person boxes              : {summary['counts']['total_missed_small_persons']}/{summary['counts']['total_small_gt_persons']}")
    print("seed_error_ids:")
    for sid in seed_error_ids:
        r = per_image_results[sid]
        print(f"  - {sid} (missed {r['num_missed_small_persons']}/{r['num_small_gt_persons']} small person boxes)")
    print(f"\nSaved:\n  - {preds_out_path}\n  - {verify_out_path}\n  - {seed_out_path}")


if __name__ == "__main__":
    main()
