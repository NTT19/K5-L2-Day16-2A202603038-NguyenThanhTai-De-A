#!/usr/bin/env python3
"""
Phase 15-40 (Person 2) — Smoke Test for SSDlite320 + ResNet18 Embeddings on 5 dev images.

Verifies:
  1. Downloading/loading 5 dev images cleanly from A/data_manifest.csv (no pool GT touched).
  2. Running torchvision ssdlite320_mobilenet_v3_large (COCO_V1) on CPU.
  3. Extracting 512-D L2-normalized ResNet18 embeddings and computing pairwise cosine similarity.
  4. Saving diagnostic summary to work/smoke_test_5imgs.json.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.models import (
    ensure_images_for_rows,
    extract_resnet18_embeddings,
    load_manifest_rows,
    load_resnet18_embedder,
    load_ssdlite320,
    run_ssdlite320,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Smoke test SSDlite320 + ResNet18 on 5 dev images.")
    parser.add_argument("--manifest", type=Path, default=ROOT_DIR / "A" / "data_manifest.csv")
    parser.add_argument("--num-images", type=int, default=5)
    parser.add_argument("--score-thr", type=float, default=0.30)
    parser.add_argument("--out-json", type=Path, default=ROOT_DIR / "work" / "smoke_test_5imgs.json")
    args = parser.parse_args()

    print(f"[1/4] Reading first {args.num_images} dev rows from {args.manifest} ...")
    dev_rows = load_manifest_rows(args.manifest, roles=("dev",), limit=args.num_images)
    if len(dev_rows) < args.num_images:
        raise RuntimeError(f"Expected {args.num_images} dev rows, found {len(dev_rows)}")

    items = ensure_images_for_rows(dev_rows, out_root=ROOT_DIR / "data_local" / "images")
    print(f"      Ready {len(items)} local dev images.")

    print("[2/4] Loading SSDlite320-MobileNetV3-Large (COCO_V1) and running inference on CPU ...")
    t0 = time.perf_counter()
    det_model, det_preprocess, person_id = load_ssdlite320(device="cpu")
    t_load_det = time.perf_counter() - t0

    t1 = time.perf_counter()
    det_results = run_ssdlite320(
        det_model,
        det_preprocess,
        items,
        person_label_id=person_id,
        person_only=True,
        min_score=0.05,
        device="cpu",
    )
    t_run_det = time.perf_counter() - t1
    print(
        f"      SSDlite320 loaded in {t_load_det:.2f}s | inference on {len(items)} imgs: {t_run_det:.2f}s "
        f"({t_run_det / len(items) * 1000:.1f} ms/img)"
    )

    for sid, res in det_results.items():
        dets = res["detections"]
        above_thr = [d for d in dets if d["score"] >= args.score_thr]
        low_conf = [d for d in dets if 0.05 <= d["score"] < args.score_thr]
        min_h = min((d["bbox_xywh"][3] for d in above_thr), default=None)
        min_h_str = f"{min_h:.1f}px" if min_h is not None else "n/a"
        print(
            f"      - {sid} ({res['width']}x{res['height']}): "
            f"person(score>={args.score_thr:.2f})={len(above_thr)}, "
            f"low_conf[0.05,{args.score_thr:.2f})={len(low_conf)}, min_h={min_h_str}"
        )

    print("[3/4] Loading ResNet18 (DEFAULT) and extracting 512-D L2-normalized embeddings ...")
    t2 = time.perf_counter()
    emb_model, emb_preprocess = load_resnet18_embedder(device="cpu")
    t_load_emb = time.perf_counter() - t2

    t3 = time.perf_counter()
    sample_ids, embs = extract_resnet18_embeddings(
        emb_model, emb_preprocess, items, batch_size=len(items), l2_normalize=True, device="cpu"
    )
    t_run_emb = time.perf_counter() - t3

    norms = embs.norm(p=2, dim=1)
    sim_matrix = (embs @ embs.T).tolist()
    print(
        f"      ResNet18 loaded in {t_load_emb:.2f}s | embedding {len(items)} imgs: {t_run_emb:.2f}s "
        f"({t_run_emb / len(items) * 1000:.1f} ms/img)"
    )
    print(
        f"      Embedding shape: {tuple(embs.shape)} | L2 norm range: "
        f"[{norms.min().item():.6f}, {norms.max().item():.6f}]"
    )
    print("      Pairwise cosine similarity matrix (rounded to 3 decimals):")
    for sid, row in zip(sample_ids, sim_matrix):
        row_str = "  ".join(f"{v:6.3f}" for v in row)
        print(f"        {sid}: {row_str}")

    print(f"[4/4] Saving smoke test summary to {args.out_json} ...")
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "num_images": len(items),
        "sample_ids": sample_ids,
        "score_threshold": args.score_thr,
        "timing_sec": {
            "ssdlite320_load": round(t_load_det, 3),
            "ssdlite320_infer": round(t_run_det, 3),
            "resnet18_load": round(t_load_emb, 3),
            "resnet18_embed": round(t_run_emb, 3),
        },
        "embedding_shape": list(embs.shape),
        "embedding_l2_norm_range": [round(norms.min().item(), 6), round(norms.max().item(), 6)],
        "pairwise_cosine_similarity": [[round(v, 4) for v in row] for row in sim_matrix],
        "detections": det_results,
    }
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print("Done! Smoke test passed.")


if __name__ == "__main__":
    main()
