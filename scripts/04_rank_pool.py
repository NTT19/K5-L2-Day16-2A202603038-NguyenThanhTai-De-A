#!/usr/bin/env python3
"""
Phase 40-75 (Person 2) — Rank unlabeled pool images and lock top K=20 lists.

Strictly leak-free: NEVER reads locked/pool_gt_LOCKED.json or any pool ground-truth labels.
Uses ONLY:
  - work/seed_error_ids.json  (7 verified small-person error IDs from dev)
  - work/pool_metadata.csv    (160 unlabeled pool image metadata rows)
  - A/data_manifest.csv       (to fetch the 7 dev seed images if not already cached locally)

Methods executed:
  1. baseline           : Random sampling without replacement (seed=16) on sorted pool IDs
     + baseline_multi   : Bonus 10 seeds (16..25) for mean +/- std stability reporting
  2. proposed           : ResNet18 (DEFAULT) 512-D L2-normalized max cosine similarity to E_seed
  3. proposed_lowconf   : (Bonus) SSDlite320 low-confidence small person box signal
                          (person predictions with score in [0.05, 0.30) and height < 32 px)

Outputs (ready for Person 1 verification in Phase 75-100):
  - work/pool_ssdlite_preds.json     (SSDlite320 COCO_V1 preds on 160 pool imgs, min_score=0.05)
  - work/pool_resnet18_ranking.json  (Full 160-image ResNet18 similarity scores + matched seed ID)
  - work/locked_selections.json      (Locked top K=20 for all methods + 10-seed baseline)
  - work/selected_locked_top20.csv   (Flat CSV of top K=20 for baseline, proposed, proposed_lowconf)
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import random
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.models import (
    extract_resnet18_embeddings,
    load_manifest_rows,
    load_resnet18_embedder,
    load_ssdlite320,
    run_ssdlite320,
)


def download_one(task: tuple[str, str, Path, int]) -> tuple[str, Path]:
    sample_id, url, dest, timeout = task
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return sample_id, dest
    req = urllib.request.Request(url, headers={"User-Agent": "Day16-TrackA-Lab/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(dest, "wb") as f:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            f.write(chunk)
    return sample_id, dest


def ensure_images_parallel(
    tasks: list[tuple[str, str, Path, int]],
    max_workers: int = 8,
) -> list[tuple[str, Path]]:
    missing = [t for t in tasks if not (t[2].exists() and t[2].stat().st_size > 0)]
    if missing:
        print(f"      Downloading {len(missing)} missing images (workers={max_workers}) ...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
            list(pool.map(download_one, missing))
    return [(t[0], t[2]) for t in tasks]


def load_pool_metadata(pool_csv: Path) -> list[dict[str, str]]:
    with open(pool_csv, "r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def rank_lowconf_small_box(
    pool_preds: dict[str, dict],
    score_low: float = 0.05,
    score_high: float = 0.30,
    small_h: float = 32.0,
    near_small_h: float = 64.0,
) -> list[dict]:
    """
    Bonus Method 2 (zero pool labels):
    Rank unlabeled pool images by SSDlite320's sub-threshold small-person signal:
      Tier 1: >=1 person detection with score in [0.05, 0.30) and height < 32 px
              sorted by (max_score, count) desc
      Tier 2: >=1 person detection with score in [0.05, 0.30) and height < 64 px
              sorted by (max_score, -min_height) desc
      Tier 3: >=1 person detection with score in [0.05, 0.30) (any height)
              sorted by max_score desc
      Tier 4: no low-conf person detection (sorted by sample_id asc)
    """
    rows: list[dict] = []
    for sample_id, entry in pool_preds.items():
        dets = entry.get("detections", [])
        low_all = [d for d in dets if score_low <= d["score"] < score_high]
        low_small = [d for d in low_all if d["bbox_xywh"][3] < small_h]
        low_near = [d for d in low_all if d["bbox_xywh"][3] < near_small_h]

        if low_small:
            best = max(low_small, key=lambda d: d["score"])
            tier = 1
            primary_score = best["score"]
            sort_key = (3, best["score"], len(low_small), -best["bbox_xywh"][3], sample_id)
            detail = (
                f"tier1_lowconf_h<32: count={len(low_small)}, "
                f"max_score={best['score']:.4f}, h={best['bbox_xywh'][3]:.1f}px"
            )
        elif low_near:
            best = max(low_near, key=lambda d: d["score"])
            min_h = min(d["bbox_xywh"][3] for d in low_near)
            tier = 2
            primary_score = best["score"]
            sort_key = (2, best["score"], len(low_near), -min_h, sample_id)
            detail = (
                f"tier2_lowconf_h<64: count={len(low_near)}, "
                f"max_score={best['score']:.4f}, min_h={min_h:.1f}px"
            )
        elif low_all:
            best = max(low_all, key=lambda d: d["score"])
            min_h = min(d["bbox_xywh"][3] for d in low_all)
            tier = 3
            primary_score = best["score"]
            sort_key = (1, best["score"], len(low_all), -min_h, sample_id)
            detail = (
                f"tier3_lowconf_any: count={len(low_all)}, "
                f"max_score={best['score']:.4f}, min_h={min_h:.1f}px"
            )
        else:
            tier = 4
            primary_score = 0.0
            sort_key = (0, 0.0, 0, 0.0, sample_id)
            detail = "tier4_no_lowconf_person"

        rows.append(
            {
                "sample_id": sample_id,
                "tier": tier,
                "score": round(float(primary_score), 6),
                "lowconf_small_count": len(low_small),
                "lowconf_near_small_count": len(low_near),
                "lowconf_all_count": len(low_all),
                "detail": detail,
                "_sort_key": sort_key,
            }
        )

    # Sort descending on numeric priority fields, ascending on sample_id for deterministic tie-break
    rows.sort(
        key=lambda r: (
            -r["_sort_key"][0],
            -r["_sort_key"][1],
            -r["_sort_key"][2],
            -r["_sort_key"][3],
            r["sample_id"],
        )
    )
    for r in rows:
        del r["_sort_key"]
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Rank unlabeled pool images and lock top K=20.")
    parser.add_argument("--seed-json", type=Path, default=ROOT_DIR / "work" / "seed_error_ids.json")
    parser.add_argument("--pool-csv", type=Path, default=ROOT_DIR / "work" / "pool_metadata.csv")
    parser.add_argument("--manifest", type=Path, default=ROOT_DIR / "A" / "data_manifest.csv")
    parser.add_argument("--k", type=int, default=20)
    parser.add_argument("--baseline-seed", type=int, default=16)
    parser.add_argument("--bonus-num-seeds", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--reuse-pool-preds", action="store_true")
    args = parser.parse_args()

    t_total = time.perf_counter()

    # 1. Load seed_error_ids (from dev) and pool_metadata (unlabeled)
    with open(args.seed_json, "r", encoding="utf-8") as f:
        seed_meta = json.load(f)
    seed_error_ids: list[str] = seed_meta["seed_error_ids"]
    if not seed_error_ids:
        raise RuntimeError("seed_error_ids is empty!")

    pool_rows = load_pool_metadata(args.pool_csv)
    pool_ids_sorted = sorted(r["sample_id"] for r in pool_rows)
    pool_row_by_id = {r["sample_id"]: r for r in pool_rows}

    dev_rows = load_manifest_rows(args.manifest, roles=("dev",))
    dev_row_by_id = {r["sample_id"]: r for r in dev_rows}

    print(f"[1/5] Loaded {len(seed_error_ids)} seed errors from dev and {len(pool_ids_sorted)} unlabeled pool images.")

    # Ensure 7 seed dev images + 160 pool images exist locally
    seed_tasks = [
        (
            sid,
            dev_row_by_id[sid]["source_url"],
            ROOT_DIR / "data_local" / "images" / "dev" / f"{sid}.jpg",
            30,
        )
        for sid in seed_error_ids
    ]
    pool_tasks = [
        (
            sid,
            pool_row_by_id[sid]["coco_url"],
            ROOT_DIR / pool_row_by_id[sid]["local_relpath"],
            30,
        )
        for sid in pool_ids_sorted
    ]
    seed_items = ensure_images_parallel(seed_tasks, max_workers=8)
    pool_items = ensure_images_parallel(pool_tasks, max_workers=8)
    print(f"      Verified local images: {len(seed_items)} dev seeds + {len(pool_items)} pool images.")

    # 2. Method 1: Baseline (seed=16) + Bonus 10 seeds (16..25)
    print(f"[2/5] Running baseline (seed={args.baseline_seed}) + {args.bonus_num_seeds} bonus seeds ...")
    baseline_seeds = [args.baseline_seed + i for i in range(args.bonus_num_seeds)]
    baseline_multi: dict[str, list[str]] = {}
    for s in baseline_seeds:
        baseline_multi[str(s)] = random.Random(s).sample(pool_ids_sorted, args.k)

    baseline_top_k = [
        {
            "rank": idx,
            "sample_id": sid,
            "score": None,
            "detail": f"random_sample(seed={args.baseline_seed})",
        }
        for idx, sid in enumerate(baseline_multi[str(args.baseline_seed)], start=1)
    ]

    # 3. Method 2: Proposed (ResNet18 max cosine similarity against E_seed)
    print("[3/5] Running proposed (ResNet18 512-D L2-normalized max cosine similarity) ...")
    t_emb = time.perf_counter()
    emb_model, emb_preprocess = load_resnet18_embedder(device="cpu")
    seed_emb_ids, seed_embs = extract_resnet18_embeddings(
        emb_model, emb_preprocess, seed_items, batch_size=len(seed_items), l2_normalize=True, device="cpu"
    )
    pool_emb_ids, pool_embs = extract_resnet18_embeddings(
        emb_model, emb_preprocess, pool_items, batch_size=args.batch_size, l2_normalize=True, device="cpu"
    )
    sim_matrix = pool_embs @ seed_embs.T  # (160, 7)
    max_vals, argmax_idx = sim_matrix.max(dim=1)
    t_emb_sec = time.perf_counter() - t_emb

    proposed_all: list[dict] = []
    for sid, val, best_j in zip(pool_emb_ids, max_vals.tolist(), argmax_idx.tolist()):
        best_seed = seed_emb_ids[best_j]
        proposed_all.append(
            {
                "sample_id": sid,
                "score": round(float(val), 6),
                "best_seed_id": best_seed,
                "detail": f"max_cos={val:.4f} (nearest_seed={best_seed})",
            }
        )
    proposed_all.sort(key=lambda r: (-r["score"], r["sample_id"]))
    proposed_top_k = [
        {
            "rank": idx,
            "sample_id": r["sample_id"],
            "score": r["score"],
            "best_seed_id": r["best_seed_id"],
            "detail": r["detail"],
        }
        for idx, r in enumerate(proposed_all[: args.k], start=1)
    ]
    print(
        f"      ResNet18 finished in {t_emb_sec:.2f}s | top-1 score={proposed_top_k[0]['score']:.4f}, "
        f"top-{args.k} score={proposed_top_k[-1]['score']:.4f}"
    )

    # 4. Method 3 (Bonus): SSDlite320 low-confidence small person box signal
    pool_preds_path = ROOT_DIR / "work" / "pool_ssdlite_preds.json"
    if args.reuse_pool_preds and pool_preds_path.exists():
        print(f"[4/5] Reusing cached SSDlite320 pool predictions from {pool_preds_path} ...")
        with open(pool_preds_path, "r", encoding="utf-8") as f:
            pool_preds = json.load(f)
        t_det_sec = 0.0
    else:
        print("[4/5] Running SSDlite320 on 160 unlabeled pool images (min_score=0.05) for Bonus Method 2 ...")
        t_det = time.perf_counter()
        det_model, det_preprocess, person_id = load_ssdlite320(device="cpu")
        pool_preds = run_ssdlite320(
            det_model,
            det_preprocess,
            pool_items,
            person_label_id=person_id,
            person_only=True,
            min_score=0.05,
            device="cpu",
        )
        t_det_sec = time.perf_counter() - t_det
        with open(pool_preds_path, "w", encoding="utf-8") as f:
            json.dump(pool_preds, f, indent=2, ensure_ascii=False)
        print(f"      SSDlite320 finished in {t_det_sec:.2f}s -> saved {pool_preds_path}")

    lowconf_all = rank_lowconf_small_box(
        pool_preds, score_low=0.05, score_high=0.30, small_h=32.0, near_small_h=64.0
    )
    tier_counts = {t: sum(1 for r in lowconf_all if r["tier"] == t) for t in (1, 2, 3, 4)}
    lowconf_top_k = [
        {
            "rank": idx,
            "sample_id": r["sample_id"],
            "score": r["score"],
            "tier": r["tier"],
            "lowconf_small_count": r["lowconf_small_count"],
            "detail": r["detail"],
        }
        for idx, r in enumerate(lowconf_all[: args.k], start=1)
    ]
    print(f"      Bonus Method 2 tier counts across 160 pool imgs: {tier_counts}")
    print(
        f"      Top-{args.k} tier breakdown: "
        f"tier1(h<32)={sum(1 for r in lowconf_top_k if r['tier'] == 1)}, "
        f"tier2(h<64)={sum(1 for r in lowconf_top_k if r['tier'] == 2)}, "
        f"tier3(any)={sum(1 for r in lowconf_top_k if r['tier'] == 3)}"
    )

    # 5. Save full ResNet18 ranking + locked selections (JSON & CSV)
    print("[5/5] Saving locked top K=20 lists for Person 1 ...")
    resnet_rank_path = ROOT_DIR / "work" / "pool_resnet18_ranking.json"
    with open(resnet_rank_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "seed_error_ids": seed_error_ids,
                "num_pool": len(proposed_all),
                "ranking": proposed_all,
            },
            f,
            indent=2,
            ensure_ascii=False,
        )

    locked_json_path = ROOT_DIR / "work" / "locked_selections.json"
    locked_payload = {
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "pool_gt_accessed": False,
        "k": args.k,
        "num_pool": len(pool_ids_sorted),
        "seed_error_ids": seed_error_ids,
        "baseline_primary_seed": args.baseline_seed,
        "baseline_bonus_seeds": baseline_seeds,
        "timing_sec": {
            "resnet18_embed": round(t_emb_sec, 3),
            "ssdlite320_pool_infer": round(t_det_sec, 3),
            "total": round(time.perf_counter() - t_total, 3),
        },
        "lowconf_tier_counts_pool": tier_counts,
        "selections": {
            "baseline": baseline_top_k,
            "proposed": proposed_top_k,
            "proposed_lowconf": lowconf_top_k,
        },
        "baseline_multi_seed": baseline_multi,
    }
    with open(locked_json_path, "w", encoding="utf-8") as f:
        json.dump(locked_payload, f, indent=2, ensure_ascii=False)

    locked_csv_path = ROOT_DIR / "work" / "selected_locked_top20.csv"
    with open(locked_csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["method", "rank", "sample_id", "score", "detail"])
        for method_name in ("baseline", "proposed", "proposed_lowconf"):
            for row in locked_payload["selections"][method_name]:
                writer.writerow(
                    [
                        method_name,
                        row["rank"],
                        row["sample_id"],
                        "" if row["score"] is None else f"{row['score']:.6f}",
                        row["detail"],
                    ]
                )

    # Overlap summary (for quick sanity check)
    set_base = {r["sample_id"] for r in baseline_top_k}
    set_prop = {r["sample_id"] for r in proposed_top_k}
    set_lowc = {r["sample_id"] for r in lowconf_top_k}
    print(f"      Overlap: baseline∩proposed={len(set_base & set_prop)}, "
          f"baseline∩lowconf={len(set_base & set_lowc)}, "
          f"proposed∩lowconf={len(set_prop & set_lowc)}")
    print(f"Done! Locked selections saved to:\n  - {locked_json_path}\n  - {locked_csv_path}")


if __name__ == "__main__":
    main()
