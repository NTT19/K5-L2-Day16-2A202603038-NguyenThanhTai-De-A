#!/usr/bin/env python3
"""
Phase 75-100 (Person 1) — Unlock Pool GT, Verify Locked Top-K Selections,
Compute Metrics (rates with numerator/denominator & percentage-point diffs),
Export A/evidence/selected.csv, and Render Shareable CC-Attributed Figures.

Strictly verifies:
  - Locked selections were created without touching pool GT (`pool_gt_accessed == False`).
  - Every selected sample belongs to `role == pool` in `A/data_manifest.csv`.
  - Every rendered image figure strictly has `share_allowed == yes` (never NoDerivs).

Outputs:
  - A/evidence/selected.csv                  (UTF-8, baseline seed=16 + proposed, K=20 each)
  - A/evidence/figures/fig01..fig05_*.png    (5 CC-attributed case figures: 3 verified=true, 2 verified=false)
  - A/evidence/figures/fig06_method_comparison.png (summary comparison chart)
  - work/pool_verification_summary.json      (complete metrics, 10-seed stats, bonus method, attributions)
  - work/bonus_selected_verified.csv         (verified top-20 table for Bonus Method 2: proposed_lowconf)
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.verify import verify_failure

CC_SHORT_NAMES = {
    "http://creativecommons.org/licenses/by/2.0/": "CC BY 2.0",
    "http://creativecommons.org/licenses/by-sa/2.0/": "CC BY-SA 2.0",
    "http://creativecommons.org/licenses/by-nc/2.0/": "CC BY-NC 2.0",
    "http://creativecommons.org/licenses/by-nc-sa/2.0/": "CC BY-NC-SA 2.0",
    "http://creativecommons.org/licenses/by-nd/2.0/": "CC BY-ND 2.0",
    "http://creativecommons.org/licenses/by-nc-nd/2.0/": "CC BY-NC-ND 2.0",
}


def load_manifest(path: Path) -> dict[str, dict[str, str]]:
    with open(path, "r", encoding="utf-8", newline="") as f:
        return {row["sample_id"]: row for row in csv.DictReader(f)}


def load_coco_attribution(ann_path: Path) -> dict[int, dict[str, str]]:
    """Optionally load flickr_url and human-readable license name from cached COCO json."""
    if not ann_path.exists():
        return {}
    with open(ann_path, "r", encoding="utf-8") as f:
        coco = json.load(f)
    lic_by_id = {lic["id"]: lic for lic in coco.get("licenses", [])}
    out: dict[int, dict[str, str]] = {}
    for im in coco.get("images", []):
        lic = lic_by_id.get(im.get("license"), {})
        out[int(im["id"])] = {
            "coco_url": im.get("coco_url", ""),
            "flickr_url": im.get("flickr_url", ""),
            "license_name": lic.get("name", ""),
            "license_url": lic.get("url", ""),
        }
    return out


def format_cc_label(license_ref: str) -> str:
    url = license_ref.strip()
    return CC_SHORT_NAMES.get(url.lower(), url)


def compute_method_metrics(
    selections: list[dict[str, Any]],
    verifications: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    k = len(selections)
    verified_ids = [r["sample_id"] for r in selections if verifications[r["sample_id"]]["verified"]]
    hits = len(verified_ids)
    rate_pct = (100.0 * hits / k) if k > 0 else 0.0
    total_missed_boxes = sum(
        verifications[r["sample_id"]]["num_missed_small_persons"] for r in selections
    )
    return {
        "hits": hits,
        "k": k,
        "fraction": f"{hits}/{k}",
        "rate_pct": round(rate_pct, 2),
        "total_missed_small_boxes": total_missed_boxes,
        "verified_sample_ids": verified_ids,
    }


def select_figure_cases(
    locked: dict[str, Any],
    verifications: dict[str, dict[str, Any]],
    manifest: dict[str, dict[str, str]],
    max_true: int = 3,
    max_false: int = 2,
) -> list[dict[str, Any]]:
    """
    Deterministically select share_allowed=yes cases for visual evidence:
      - Up to `max_true` verified=true cases from `proposed` (and note co-occurrence in baseline/lowconf).
      - Up to `max_false` verified=false cases from `proposed`:
          1. Highest-ranked shareable false positive in `proposed` (no small persons / background match)
          2. First shareable false positive in `proposed` that ALSO appears in `proposed_lowconf` (or has GT persons)
    """
    baseline_rank = {r["sample_id"]: r["rank"] for r in locked["selections"]["baseline"]}
    proposed_items = locked["selections"]["proposed"]
    lowconf_rank = {r["sample_id"]: r["rank"] for r in locked["selections"]["proposed_lowconf"]}

    cases: list[dict[str, Any]] = []
    chosen_ids: set[str] = set()

    def build_tags(sid: str) -> list[str]:
        tags = []
        p_rank = next((r["rank"] for r in proposed_items if r["sample_id"] == sid), None)
        if p_rank is not None:
            tags.append(f"proposed #{p_rank}")
        if sid in baseline_rank:
            tags.append(f"baseline #{baseline_rank[sid]}")
        if sid in lowconf_rank:
            tags.append(f"lowconf #{lowconf_rank[sid]}")
        return tags

    # 1. Shareable verified=true cases from proposed
    for item in proposed_items:
        if len(cases) >= max_true:
            break
        sid = item["sample_id"]
        if verifications[sid]["verified"] and manifest[sid]["share_allowed"] == "yes":
            cases.append(
                {
                    "sample_id": sid,
                    "verified": True,
                    "proposed_rank": item["rank"],
                    "proposed_score": item["score"],
                    "nearest_seed_id": item.get("best_seed_id"),
                    "tags": build_tags(sid),
                    "role_note": "Ca lỗi đã xác minh (verified=true): SSDlite320 bỏ sót người nhỏ (h < 32 px)",
                }
            )
            chosen_ids.add(sid)

    # 2. Shareable verified=false cases from proposed (for error analysis)
    false_added = 0
    # 2a. Highest-ranked shareable verified=false (classic ResNet18 global-background FP)
    for item in proposed_items:
        sid = item["sample_id"]
        if sid in chosen_ids:
            continue
        if (not verifications[sid]["verified"]) and manifest[sid]["share_allowed"] == "yes":
            cases.append(
                {
                    "sample_id": sid,
                    "verified": False,
                    "proposed_rank": item["rank"],
                    "proposed_score": item["score"],
                    "nearest_seed_id": item.get("best_seed_id"),
                    "tags": build_tags(sid),
                    "role_note": "Ca sai thứ hạng cao của proposed (verified=false): tương đồng bối cảnh toàn cảnh nhưng không có người nhỏ",
                }
            )
            chosen_ids.add(sid)
            false_added += 1
            break

    # 2b. Shareable verified=false that overlaps with proposed_lowconf (both methods fooled by non-small/crowd people)
    if false_added < max_false:
        for item in proposed_items:
            sid = item["sample_id"]
            if sid in chosen_ids:
                continue
            if (
                (not verifications[sid]["verified"])
                and manifest[sid]["share_allowed"] == "yes"
                and sid in lowconf_rank
            ):
                cases.append(
                    {
                        "sample_id": sid,
                        "verified": False,
                        "proposed_rank": item["rank"],
                        "proposed_score": item["score"],
                        "nearest_seed_id": item.get("best_seed_id"),
                        "tags": build_tags(sid),
                        "role_note": "Ca sai chung của proposed & lowconf (verified=false): có người nhưng chiều cao >= 32 px (không thuộc lỗi mục tiêu)",
                    }
                )
                chosen_ids.add(sid)
                false_added += 1
                break

    # Fallback if fewer than max_false found
    if false_added < max_false:
        for item in proposed_items:
            if false_added >= max_false:
                break
            sid = item["sample_id"]
            if sid in chosen_ids:
                continue
            if (not verifications[sid]["verified"]) and manifest[sid]["share_allowed"] == "yes":
                cases.append(
                    {
                        "sample_id": sid,
                        "verified": False,
                        "proposed_rank": item["rank"],
                        "proposed_score": item["score"],
                        "nearest_seed_id": item.get("best_seed_id"),
                        "tags": build_tags(sid),
                        "role_note": "Ca sai của proposed (verified=false)",
                    }
                )
                chosen_ids.add(sid)
                false_added += 1

    # Assign deterministic output filenames
    for idx, c in enumerate(cases, start=1):
        ver_str = "true" if c["verified"] else "false"
        c["filename"] = f"fig{idx:02d}_verified_{ver_str}_{c['sample_id']}.png"
        c["rel_ref_from_A"] = f"evidence/figures/{c['filename']}"

    return cases


def compute_zoom_crop_box(
    missed_boxes: list[dict[str, Any]],
    img_w: int,
    img_h: int,
) -> tuple[int, int, int, int]:
    """Compute a padded crop around the most prominent missed small person cluster."""
    # Sort missed boxes by height descending so the zoom focuses on a clear missed small person
    # and include nearby missed boxes within a moderate window.
    anchor = max(missed_boxes, key=lambda b: b["height_px"])
    ax1, ay1, ax2, ay2 = anchor["bbox_xyxy"]
    acx = 0.5 * (ax1 + ax2)
    acy = 0.5 * (ay1 + ay2)

    # Gather boxes within 110 px of anchor center so multiple nearby missed people show together
    cluster = [anchor]
    for b in missed_boxes:
        if b is anchor:
            continue
        bx1, by1, bx2, by2 = b["bbox_xyxy"]
        bcx, bcy = 0.5 * (bx1 + bx2), 0.5 * (by1 + by2)
        if math.hypot(bcx - acx, bcy - acy) <= 120.0:
            cluster.append(b)

    x1 = min(b["bbox_xyxy"][0] for b in cluster)
    y1 = min(b["bbox_xyxy"][1] for b in cluster)
    x2 = max(b["bbox_xyxy"][2] for b in cluster)
    y2 = max(b["bbox_xyxy"][3] for b in cluster)

    bw = max(x2 - x1, 20.0)
    bh = max(y2 - y1, 20.0)
    pad = max(35.0, 0.45 * max(bw, bh))

    cx1 = max(0, int(math.floor(x1 - pad)))
    cy1 = max(0, int(math.floor(y1 - pad)))
    cx2 = min(img_w, int(math.ceil(x2 + pad)))
    cy2 = min(img_h, int(math.ceil(y2 + pad)))

    # Ensure minimum readable crop size (at least 140x120 if image allows)
    min_w = min(img_w, 160)
    min_h = min(img_h, 140)
    if cx2 - cx1 < min_w:
        mid = 0.5 * (cx1 + cx2)
        cx1 = max(0, int(round(mid - min_w / 2)))
        cx2 = min(img_w, cx1 + min_w)
        cx1 = max(0, cx2 - min_w)
    if cy2 - cy1 < min_h:
        mid = 0.5 * (cy1 + cy2)
        cy1 = max(0, int(round(mid - min_h / 2)))
        cy2 = min(img_h, cy1 + min_h)
        cy1 = max(0, cy2 - min_h)

    return cx1, cy1, cx2, cy2


def draw_case_figure(
    case: dict[str, Any],
    manifest_row: dict[str, str],
    coco_attr: dict[str, str],
    gt_entry: dict[str, Any],
    pred_entry: dict[str, Any],
    ver_res: dict[str, Any],
    img_path: Path,
    out_path: Path,
    score_thresh: float = 0.30,
    seed_context: dict[str, Any] | None = None,
) -> None:
    # STRICT LICENSING GUARD: never render or export non-shareable (NoDerivs) images
    if manifest_row["share_allowed"] != "yes":
        raise PermissionError(
            f"Refusing to visualize {case['sample_id']}: share_allowed={manifest_row['share_allowed']}"
        )
    lic_lower = manifest_row["license_ref"].lower()
    if "by-nd" in lic_lower or "by-nc-nd" in lic_lower:
        raise PermissionError(
            f"Refusing to visualize NoDerivs image {case['sample_id']}: {manifest_row['license_ref']}"
        )

    img = Image.open(img_path).convert("RGB")
    img_w, img_h = img.size

    gt_anns = gt_entry.get("person_annotations", [])
    preds = pred_entry.get("detections", [])
    hi_preds = [p for p in preds if float(p["score"]) >= score_thresh]
    lo_small_preds = [
        p
        for p in preds
        if 0.05 <= float(p["score"]) < score_thresh and float(p["bbox_xywh"][3]) < 32.0
    ]

    missed_ids = {b["ann_id"] for b in ver_res["missed_gt_boxes"]}
    matched_ids = {b["ann_id"] for b in ver_res["matched_gt_boxes"]}

    other_gt_anns = [
        a
        for a in gt_anns
        if a.get("ann_id") not in missed_ids and a.get("ann_id") not in matched_ids
    ]

    has_zoom = bool(ver_res["missed_gt_boxes"])
    has_seed_panel = (not has_zoom) and (seed_context is not None)
    if has_seed_panel and seed_context is not None:
        seed_mf = seed_context["manifest_row"]
        if seed_mf["share_allowed"] != "yes" or "by-nd" in seed_mf["license_ref"].lower() or "by-nc-nd" in seed_mf["license_ref"].lower():
            has_seed_panel = False

    if has_zoom:
        fig, (ax_main, ax_right) = plt.subplots(
            1, 2, figsize=(13.6, 6.4), gridspec_kw={"width_ratios": [1.5, 1.0]}
        )
    elif has_seed_panel:
        fig, (ax_main, ax_right) = plt.subplots(
            1, 2, figsize=(13.6, 6.4), gridspec_kw={"width_ratios": [1.05, 1.0]}
        )
    else:
        fig, ax_main = plt.subplots(1, 1, figsize=(12.2, 6.4))
        ax_right = None

    fig.patch.set_facecolor("white")

    def draw_boxes_on_axis(
        ax: plt.Axes,
        show_other_labels: bool = True,
        show_pred_labels: bool = True,
        clip_box: tuple[int, int, int, int] | None = None,
    ) -> int:
        # 1. Other GT person boxes (h >= 32 px or iscrowd=1) in dashed muted green
        for ann in other_gt_anns:
            x, y, w, h = ann["bbox_xywh"]
            if clip_box and (x + w < clip_box[0] or x > clip_box[2] or y + h < clip_box[1] or y > clip_box[3]):
                continue
            is_crowd = int(ann.get("iscrowd", 0)) == 1
            rect = patches.Rectangle(
                (x, y),
                w,
                h,
                linewidth=1.35,
                edgecolor="#2ECC71",
                facecolor="none",
                linestyle="--" if not is_crowd else ":",
                alpha=0.85,
            )
            ax.add_patch(rect)
            if show_other_labels:
                # Only place label if anchor is strictly inside visible box
                lx = x
                ly = max(4, y - 3)
                if clip_box is None or (clip_box[0] + 4 <= lx <= clip_box[2] - 40 and clip_box[1] + 8 <= ly <= clip_box[3] - 6):
                    lbl = "GT crowd" if is_crowd else f"GT h={h:.0f}px"
                    ax.text(
                        lx,
                        ly,
                        lbl,
                        color="white",
                        fontsize=7.0,
                        clip_on=True,
                        bbox=dict(facecolor="#1E8449", alpha=0.72, pad=1.1, edgecolor="none"),
                    )

        # 2. SSDlite320 predictions (score >= 0.30) in solid cyan-blue
        for det in hi_preds:
            x1, y1, x2, y2 = det["bbox_xyxy"]
            w, h = x2 - x1, y2 - y1
            if clip_box and (x2 < clip_box[0] or x1 > clip_box[2] or y2 < clip_box[1] or y1 > clip_box[3]):
                continue
            rect = patches.Rectangle(
                (x1, y1),
                w,
                h,
                linewidth=2.0,
                edgecolor="#00B0FF",
                facecolor="none",
            )
            ax.add_patch(rect)
            if show_pred_labels:
                lx = x1
                ly = min(img_h - 6, y2 + 10)
                if clip_box is not None:
                    lx = max(clip_box[0] + 3, min(x1, clip_box[2] - 58))
                    ly = min(clip_box[3] - 4, y2 + 9)
                ax.text(
                    lx,
                    ly,
                    f"SSD {det['score']:.2f}",
                    color="white",
                    fontsize=7.3,
                    fontweight="bold",
                    clip_on=True,
                    bbox=dict(facecolor="#0277BD", alpha=0.86, pad=1.2, edgecolor="none"),
                )

        # 3. Missed small GT person boxes (h < 32 px, iscrowd=0) in bold red
        shown_missed = 0
        placed_label_ys: list[tuple[float, float]] = []
        for idx_m, mbox in enumerate(ver_res["missed_gt_boxes"], start=1):
            x, y, w, h = mbox["bbox_xywh"]
            if clip_box and (x + w < clip_box[0] or x > clip_box[2] or y + h < clip_box[1] or y > clip_box[3]):
                continue
            shown_missed += 1
            rect = patches.Rectangle(
                (x, y),
                w,
                h,
                linewidth=2.2 if clip_box is None else 2.4,
                edgecolor="#FF1744",
                facecolor=(1.0, 0.09, 0.27, 0.14),
            )
            ax.add_patch(rect)
            if clip_box is not None:
                # Stagger label vertically if close to a previous label to prevent overlap
                lx = max(clip_box[0] + 2, min(x, clip_box[2] - 48))
                ly = max(clip_box[1] + 9, y - 3)
                for px, py in placed_label_ys:
                    if abs(lx - px) < 55 and abs(ly - py) < 12:
                        ly = y + h + 10
                        break
                placed_label_ys.append((lx, ly))
                lbl = f"#{idx_m} ({h:.0f}px)" if len(ver_res["missed_gt_boxes"]) >= 5 else f"Missed #{idx_m} (h={h:.1f}px)"
                ax.text(
                    lx,
                    min(clip_box[3] - 4, ly),
                    lbl,
                    color="white",
                    fontsize=7.4,
                    fontweight="bold",
                    clip_on=True,
                    bbox=dict(facecolor="#D50000", alpha=0.88, pad=1.2, edgecolor="none"),
                )
        return shown_missed

    # Render main image
    ax_main.imshow(img)
    draw_boxes_on_axis(
        ax_main,
        show_other_labels=(len(other_gt_anns) <= 6),
        show_pred_labels=True,
        clip_box=None,
    )
    ax_main.set_xlim(0, img_w)
    ax_main.set_ylim(img_h, 0)
    ax_main.axis("off")

    extra_footer_seed = ""
    if has_zoom and ax_right is not None:
        zx1, zy1, zx2, zy2 = compute_zoom_crop_box(ver_res["missed_gt_boxes"], img_w, img_h)
        zoom_rect = patches.Rectangle(
            (zx1, zy1),
            zx2 - zx1,
            zy2 - zy1,
            linewidth=1.8,
            edgecolor="#FFD600",
            facecolor="none",
            linestyle="-.",
        )
        ax_main.add_patch(zoom_rect)
        ax_main.set_title(
            f"Toàn ảnh ({img_w}×{img_h} px) — Vùng phóng to viền vàng",
            fontsize=10.4,
            fontweight="bold",
            pad=8,
        )

        ax_right.imshow(img)
        shown_in_zoom = draw_boxes_on_axis(
            ax_right,
            show_other_labels=False,
            show_pred_labels=True,
            clip_box=(zx1, zy1, zx2, zy2),
        )
        ax_right.set_xlim(zx1, zx2)
        ax_right.set_ylim(zy2, zy1)
        ax_right.axis("off")
        ax_right.set_title(
            f"Phóng to vùng người nhỏ bị bỏ sót ({shown_in_zoom}/{ver_res['num_missed_small_persons']} box đỏ)",
            fontsize=10.4,
            fontweight="bold",
            color="#B71C1C",
            pad=8,
        )
    elif has_seed_panel and ax_right is not None and seed_context is not None:
        ax_main.set_title(
            f"Ảnh pool chọn nhầm ({img_w}×{img_h} px) — GT person: {ver_res['num_gt_persons']} (nhỏ: 0) | SSDlite >=0.30: {len(hi_preds)}",
            fontsize=9.8,
            fontweight="bold",
            pad=8,
        )
        seed_img = Image.open(seed_context["img_path"]).convert("RGB")
        sw, sh = seed_img.size
        ax_right.imshow(seed_img)
        for mbox in seed_context["verification"]["missed_gt_boxes"]:
            x, y, w, h = mbox["bbox_xywh"]
            ax_right.add_patch(
                patches.Rectangle(
                    (x, y),
                    w,
                    h,
                    linewidth=2.0,
                    edgecolor="#FF1744",
                    facecolor=(1.0, 0.09, 0.27, 0.14),
                )
            )
        ax_right.set_xlim(0, sw)
        ax_right.set_ylim(sh, 0)
        ax_right.axis("off")
        seed_sid = seed_context["sample_id"]
        seed_missed = seed_context["verification"]["num_missed_small_persons"]
        ax_right.set_title(
            f"Ảnh hạt giống dev gần nhất: {seed_sid} (cos={case['proposed_score']:.3f}, missed={seed_missed})",
            fontsize=9.8,
            fontweight="bold",
            color="#37474F",
            pad=8,
        )
        seed_mf = seed_context["manifest_row"]
        extra_footer_seed = (
            f"  ||  Dev seed {seed_sid}: {format_cc_label(seed_mf['license_ref'])} ({seed_mf['license_ref']}, share_allowed=yes)"
        )
    else:
        ax_main.set_title(
            f"Toàn ảnh ({img_w}×{img_h} px) — GT person: {ver_res['num_gt_persons']} (nhỏ <32px: 0) | SSDlite >=0.30: {len(hi_preds)}",
            fontsize=10.4,
            fontweight="bold",
            pad=8,
        )

    # Legend
    legend_handles = [
        patches.Patch(edgecolor="#FF1744", facecolor=(1.0, 0.09, 0.27, 0.18), linewidth=2.0, label="GT người nhỏ bị bỏ sót (h < 32 px, iscrowd=0)"),
        patches.Patch(edgecolor="#00B0FF", facecolor="none", linewidth=2.0, label="Dự đoán SSDlite320 person (score >= 0.30)"),
        patches.Patch(edgecolor="#2ECC71", facecolor="none", linewidth=1.4, linestyle="--", label="GT person khác (h >= 32 px hoặc iscrowd=1)"),
    ]
    if has_zoom:
        legend_handles.append(
            patches.Patch(edgecolor="#FFD600", facecolor="none", linewidth=1.8, linestyle="-.", label="Vùng phóng to (bên phải)")
        )
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.902),
        ncol=2,
        frameon=True,
        facecolor="#F8F9FA",
        edgecolor="#DEE2E6",
        fontsize=8.5,
    )

    # Suptitle & subtitle
    ver_badge = "VERIFIED = TRUE (LỖI MỤC TIÊU)" if case["verified"] else "VERIFIED = FALSE (KHÔNG CÓ NGƯỜI NHỎ BỊ BỎ SÓT)"
    badge_color = "#C62828" if case["verified"] else "#37474F"
    tags_str = " | ".join(case["tags"])
    fig.suptitle(
        f"{case['sample_id']}  •  [{tags_str}]  •  {ver_badge}",
        fontsize=11.6,
        fontweight="bold",
        color=badge_color,
        y=0.98,
    )

    detail_line = (
        f"ResNet18 max_cos={case['proposed_score']:.4f} (nearest dev seed: {case['nearest_seed_id']})  |  "
        f"Missed small GT: {ver_res['num_missed_small_persons']}/{ver_res['num_small_gt_persons']}  |  "
        f"All GT persons: {ver_res['num_gt_persons']}  |  "
        f"SSDlite >=0.30: {len(hi_preds)}  |  Low-conf small [0.05,0.30): {len(lo_small_preds)}"
    )
    fig.text(0.5, 0.928, detail_line, ha="center", va="center", fontsize=8.6, color="#333333")

    # CC Attribution Footer
    cc_short = format_cc_label(manifest_row["license_ref"])
    source_url = manifest_row["source_url"]
    flickr_url = coco_attr.get("flickr_url", "")
    footer_lines = [
        f"Nguồn: COCO 2017 Validation (ID {manifest_row['source_item_id']}) — {source_url}"
        + (f"  |  Flickr: {flickr_url}" if flickr_url else ""),
        f"Giấy phép: {cc_short} ({manifest_row['license_ref']}) | Nhãn COCO: CC BY 4.0 | share_allowed=yes{extra_footer_seed}",
    ]
    fig.text(
        0.5,
        0.028,
        "\n".join(footer_lines),
        ha="center",
        va="center",
        fontsize=7.5,
        color="#424242",
        bbox=dict(facecolor="#F5F5F5", edgecolor="#CFD8DC", boxstyle="round,pad=0.35"),
    )

    plt.tight_layout(rect=[0.01, 0.075, 0.99, 0.84])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def draw_comparison_chart(
    summary: dict[str, Any],
    out_path: Path,
) -> None:
    """Render a clean bar chart comparing failure discovery rates (K=20) & pool base rate."""
    base = summary["methods"]["baseline"]
    b10 = summary["bonus_baseline_10_seeds"]
    prop = summary["methods"]["proposed"]
    lowc = summary["methods"]["proposed_lowconf"]
    pool_rate = summary["pool_oracle_stats"]["verified_rate_pct"]
    pool_frac = summary["pool_oracle_stats"]["verified_fraction"]

    labels = [
        f"Baseline\n(Random, seed=16)\n{base['fraction']}",
        f"Baseline (Bonus)\n(10 seeds 16–25)\nmean {b10['mean_hits']:.2f}/20",
        f"Proposed (Chính)\n(ResNet18 Cosine)\n{prop['fraction']}",
        f"Proposed 2 (Bonus)\n(Low-conf Small Box)\n{lowc['fraction']}",
    ]
    values = [base["rate_pct"], b10["mean_rate_pct"], prop["rate_pct"], lowc["rate_pct"]]
    yerrs = [0.0, b10["stdev_rate_pp_sample"], 0.0, 0.0]
    colors = ["#78909C", "#90A4AE", "#1E88E5", "#43A047"]

    fig, ax = plt.subplots(figsize=(9.5, 5.4))
    fig.patch.set_facecolor("white")

    bars = ax.bar(
        range(len(labels)),
        values,
        color=colors,
        edgecolor="#263238",
        linewidth=1.0,
        width=0.56,
    )
    ax.errorbar(
        [1],
        [b10["mean_rate_pct"]],
        yerr=[b10["stdev_rate_pp_sample"]],
        fmt="none",
        ecolor="#37474F",
        elinewidth=1.6,
        capsize=6,
    )

    # Pool base rate horizontal reference line
    ax.axhline(
        pool_rate,
        color="#E53935",
        linestyle="--",
        linewidth=1.5,
        label=f"Tỷ lệ nền toàn kho pool ({pool_frac} = {pool_rate:.2f}%)",
    )

    for idx, (bar, val) in enumerate(zip(bars, values)):
        y_text = val + (yerrs[idx] if yerrs[idx] > 0 else 0) + 1.4
        extra = ""
        if idx == 1:
            extra = f"\n(±{b10['stdev_rate_pp_sample']:.1f} pp)"
        elif idx == 2:
            diff = prop["rate_pct"] - base["rate_pct"]
            extra = f"\n({diff:+.1f} pp vs seed=16)"
        elif idx == 3:
            diff = lowc["rate_pct"] - base["rate_pct"]
            extra = f"\n({diff:+.1f} pp vs seed=16)"
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            y_text,
            f"{val:.1f}%{extra}",
            ha="center",
            va="bottom",
            fontsize=9.2,
            fontweight="bold",
            color="#212121",
        )

    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, fontsize=9.2)
    ax.set_ylabel("Tỷ lệ ảnh lỗi mục tiêu đã xác minh (% trên K = 20)", fontsize=10.2, fontweight="bold")
    ax.set_ylim(0, max(values) + 13.0)
    ax.grid(axis="y", linestyle=":", alpha=0.55)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.set_title(
        "So sánh tỷ lệ tìm ảnh có người nhỏ bị SSDlite320 bỏ sót (K = 20, pool = 160 ảnh)",
        fontsize=11.8,
        fontweight="bold",
        pad=14,
    )
    ax.legend(loc="upper left", frameon=True, facecolor="#FFF8F8", edgecolor="#FFCDD2", fontsize=9.2)

    fig.text(
        0.5,
        0.02,
        "Giao thức xác minh: GT person (iscrowd=0, h < 32 px) bị bỏ sót nếu không có dự đoán SSDlite320 đạt score >= 0.30 & IoU >= 0.50.",
        ha="center",
        va="center",
        fontsize=8.2,
        color="#546E7A",
    )

    plt.tight_layout(rect=[0.01, 0.05, 0.99, 0.98])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Unlock pool GT, verify locked top-K selections, export A/evidence/selected.csv & figures."
    )
    parser.add_argument("--score-thresh", type=float, default=0.30)
    parser.add_argument("--iou-thresh", type=float, default=0.50)
    parser.add_argument("--max-height", type=float, default=32.0)
    parser.add_argument("--manifest", type=Path, default=ROOT_DIR / "A" / "data_manifest.csv")
    parser.add_argument("--locked-selections", type=Path, default=ROOT_DIR / "work" / "locked_selections.json")
    parser.add_argument("--pool-preds", type=Path, default=ROOT_DIR / "work" / "pool_ssdlite_preds.json")
    parser.add_argument("--pool-gt", type=Path, default=ROOT_DIR / "locked" / "pool_gt_LOCKED.json")
    parser.add_argument(
        "--coco-ann", type=Path, default=ROOT_DIR / "data_local" / "annotations" / "instances_val2017.json"
    )
    args = parser.parse_args()

    # 1. Load inputs
    manifest = load_manifest(args.manifest)
    with open(args.locked_selections, "r", encoding="utf-8") as f:
        locked = json.load(f)
    with open(args.pool_preds, "r", encoding="utf-8") as f:
        pool_preds = json.load(f)
    with open(args.pool_gt, "r", encoding="utf-8") as f:
        pool_gt = json.load(f)

    if locked.get("pool_gt_accessed", True) is not False:
        raise RuntimeError("Integrity check failed: locked_selections.json must have pool_gt_accessed=false!")

    pool_ids = {sid for sid, row in manifest.items() if row["role"] == "pool"}
    assert set(pool_gt.keys()) == pool_ids, (
        f"pool_gt keys ({len(pool_gt)}) != manifest pool IDs ({len(pool_ids)})"
    )
    assert set(pool_preds.keys()) == pool_ids, (
        f"pool_preds keys ({len(pool_preds)}) != manifest pool IDs ({len(pool_ids)})"
    )

    k = int(locked["k"])
    for method_name in ("baseline", "proposed", "proposed_lowconf"):
        items = locked["selections"][method_name]
        assert len(items) == k, f"{method_name} length {len(items)} != K={k}"
        sids = [r["sample_id"] for r in items]
        assert len(set(sids)) == k, f"Duplicate sample_id in {method_name}"
        assert all(sid in pool_ids for sid in sids), f"Non-pool sample_id in {method_name}"
        assert [r["rank"] for r in items] == list(range(1, k + 1)), f"Invalid ranks in {method_name}"

    # 2. Verify all 160 pool images using independent verify_failure()
    verifications: dict[str, dict[str, Any]] = {}
    for sid in sorted(pool_ids):
        verifications[sid] = verify_failure(
            preds=pool_preds[sid],
            gt=pool_gt[sid],
            score_thresh=args.score_thresh,
            iou_thresh=args.iou_thresh,
            max_person_height=args.max_height,
        )

    # 3. Compute metrics
    total_pool = len(pool_ids)
    pool_has_small = sum(1 for r in verifications.values() if r["num_small_gt_persons"] > 0)
    pool_verified = sum(1 for r in verifications.values() if r["verified"])
    pool_total_small_boxes = sum(r["num_small_gt_persons"] for r in verifications.values())
    pool_missed_small_boxes = sum(r["num_missed_small_persons"] for r in verifications.values())

    m_base = compute_method_metrics(locked["selections"]["baseline"], verifications)
    m_prop = compute_method_metrics(locked["selections"]["proposed"], verifications)
    m_lowc = compute_method_metrics(locked["selections"]["proposed_lowconf"], verifications)

    # 10-seed baseline statistics
    per_seed_stats: list[dict[str, Any]] = []
    for seed_str, sids in locked["baseline_multi_seed"].items():
        hits = sum(1 for sid in sids if verifications[sid]["verified"])
        per_seed_stats.append(
            {
                "seed": int(seed_str),
                "hits": hits,
                "k": len(sids),
                "fraction": f"{hits}/{len(sids)}",
                "rate_pct": round(100.0 * hits / len(sids), 2),
            }
        )
    seed_hits = [x["hits"] for x in per_seed_stats]
    seed_rates = [x["rate_pct"] for x in per_seed_stats]
    b10_stats = {
        "num_seeds": len(per_seed_stats),
        "seeds": [x["seed"] for x in per_seed_stats],
        "mean_hits": round(statistics.mean(seed_hits), 2),
        "stdev_hits_sample": round(statistics.stdev(seed_hits), 2),
        "mean_rate_pct": round(statistics.mean(seed_rates), 2),
        "stdev_rate_pp_sample": round(statistics.stdev(seed_rates), 2),
        "stdev_rate_pp_pop": round(statistics.pstdev(seed_rates), 2),
        "min_fraction": f"{min(seed_hits)}/{k}",
        "max_fraction": f"{max(seed_hits)}/{k}",
        "min_rate_pct": round(min(seed_rates), 2),
        "max_rate_pct": round(max(seed_rates), 2),
        "per_seed": per_seed_stats,
    }

    diffs_pp = {
        "proposed_vs_baseline_seed16_pp": round(m_prop["rate_pct"] - m_base["rate_pct"], 2),
        "proposed_vs_baseline_10seed_mean_pp": round(m_prop["rate_pct"] - b10_stats["mean_rate_pct"], 2),
        "proposed_lowconf_vs_baseline_seed16_pp": round(m_lowc["rate_pct"] - m_base["rate_pct"], 2),
        "proposed_lowconf_vs_baseline_10seed_mean_pp": round(m_lowc["rate_pct"] - b10_stats["mean_rate_pct"], 2),
        "proposed_lowconf_vs_proposed_pp": round(m_lowc["rate_pct"] - m_prop["rate_pct"], 2),
        "proposed_vs_pool_base_rate_pp": round(m_prop["rate_pct"] - (100.0 * pool_verified / total_pool), 2),
        "proposed_lowconf_vs_pool_base_rate_pp": round(m_lowc["rate_pct"] - (100.0 * pool_verified / total_pool), 2),
    }

    # 4. Select shareable CC cases & render figures
    coco_attrs = load_coco_attribution(args.coco_ann)
    dev_ver_path = ROOT_DIR / "work" / "dev_verification.json"
    dev_ver_results: dict[str, Any] = {}
    if dev_ver_path.exists():
        with open(dev_ver_path, "r", encoding="utf-8") as f:
            dev_ver_results = json.load(f).get("results", {})

    figure_cases = select_figure_cases(locked, verifications, manifest, max_true=3, max_false=2)
    figures_dir = ROOT_DIR / "A" / "evidence" / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)

    fig_ref_by_sid: dict[str, str] = {}
    figure_manifest: list[dict[str, Any]] = []

    for case in figure_cases:
        sid = case["sample_id"]
        mf = manifest[sid]
        cid = int(mf["source_item_id"])
        attr = coco_attrs.get(cid, {})
        img_path = ROOT_DIR / "data_local" / "images" / "pool" / f"{sid}.jpg"
        out_path = figures_dir / case["filename"]

        seed_context = None
        seed_sid = case.get("nearest_seed_id")
        if (not case["verified"]) and seed_sid and seed_sid in manifest and seed_sid in dev_ver_results:
            seed_img_path = ROOT_DIR / "data_local" / "images" / "dev" / f"{seed_sid}.jpg"
            if seed_img_path.exists():
                seed_context = {
                    "sample_id": seed_sid,
                    "manifest_row": manifest[seed_sid],
                    "verification": dev_ver_results[seed_sid],
                    "img_path": seed_img_path,
                }

        draw_case_figure(
            case=case,
            manifest_row=mf,
            coco_attr=attr,
            gt_entry=pool_gt[sid],
            pred_entry=pool_preds[sid],
            ver_res=verifications[sid],
            img_path=img_path,
            out_path=out_path,
            score_thresh=args.score_thresh,
            seed_context=seed_context,
        )
        fig_ref_by_sid[sid] = case["rel_ref_from_A"]
        figure_manifest.append(
            {
                "filename": case["filename"],
                "path_from_A": case["rel_ref_from_A"],
                "sample_id": sid,
                "source_item_id": mf["source_item_id"],
                "verified": case["verified"],
                "tags": case["tags"],
                "role_note": case["role_note"],
                "share_allowed": mf["share_allowed"],
                "license_short": format_cc_label(mf["license_ref"]),
                "license_ref": mf["license_ref"],
                "source_url": mf["source_url"],
                "flickr_url": attr.get("flickr_url", ""),
                "num_missed_small_persons": verifications[sid]["num_missed_small_persons"],
                "num_small_gt_persons": verifications[sid]["num_small_gt_persons"],
                "num_gt_persons": verifications[sid]["num_gt_persons"],
                "num_preds_above_thresh": verifications[sid]["num_preds_above_thresh"],
            }
        )

    # 5. Export A/evidence/selected.csv (strictly baseline + proposed, lowercase true/false)
    selected_csv_path = ROOT_DIR / "A" / "evidence" / "selected.csv"
    selected_csv_path.parent.mkdir(parents=True, exist_ok=True)
    with open(selected_csv_path, "w", encoding="utf-8", newline="\n") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["method", "rank", "sample_id", "verified", "reference"])
        for method_name in ("baseline", "proposed"):
            for item in locked["selections"][method_name]:
                sid = item["sample_id"]
                ver_str = "true" if verifications[sid]["verified"] else "false"
                ref = fig_ref_by_sid.get(sid, "README.md")
                writer.writerow([method_name, item["rank"], sid, ver_str, ref])

    # 6. Export bonus verified CSV for proposed_lowconf
    bonus_csv_path = ROOT_DIR / "work" / "bonus_selected_verified.csv"
    with open(bonus_csv_path, "w", encoding="utf-8", newline="\n") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "method",
                "rank",
                "sample_id",
                "verified",
                "score",
                "num_missed_small",
                "num_gt_persons",
                "num_preds_above_thresh",
                "share_allowed",
                "reference",
                "detail",
            ]
        )
        for item in locked["selections"]["proposed_lowconf"]:
            sid = item["sample_id"]
            v = verifications[sid]
            writer.writerow(
                [
                    "proposed_lowconf",
                    item["rank"],
                    sid,
                    "true" if v["verified"] else "false",
                    f"{item['score']:.6f}",
                    v["num_missed_small_persons"],
                    v["num_gt_persons"],
                    v["num_preds_above_thresh"],
                    manifest[sid]["share_allowed"],
                    fig_ref_by_sid.get(sid, "README.md"),
                    item["detail"],
                ]
            )

    # 7. Save full summary JSON
    summary = {
        "protocol": {
            "score_thresh": args.score_thresh,
            "iou_thresh": args.iou_thresh,
            "max_person_height_px": args.max_height,
            "iscrowd_excluded": True,
            "k": k,
            "num_pool": total_pool,
            "baseline_primary_seed": locked["baseline_primary_seed"],
        },
        "pool_oracle_stats": {
            "num_pool_images": total_pool,
            "num_images_with_small_person": pool_has_small,
            "num_verified_failure_images": pool_verified,
            "verified_fraction": f"{pool_verified}/{total_pool}",
            "verified_rate_pct": round(100.0 * pool_verified / total_pool, 2),
            "total_small_gt_persons": pool_total_small_boxes,
            "total_missed_small_persons": pool_missed_small_boxes,
            "box_miss_rate_pct": round(
                100.0 * pool_missed_small_boxes / pool_total_small_boxes, 2
            )
            if pool_total_small_boxes > 0
            else 0.0,
        },
        "methods": {
            "baseline": m_base,
            "proposed": m_prop,
            "proposed_lowconf": m_lowc,
        },
        "bonus_baseline_10_seeds": b10_stats,
        "percentage_point_diffs": diffs_pp,
        "figures": figure_manifest,
        "per_method_details": {
            method_name: [
                {
                    "rank": item["rank"],
                    "sample_id": item["sample_id"],
                    "verified": verifications[item["sample_id"]]["verified"],
                    "share_allowed": manifest[item["sample_id"]]["share_allowed"],
                    "license_short": format_cc_label(manifest[item["sample_id"]]["license_ref"]),
                    "license_ref": manifest[item["sample_id"]]["license_ref"],
                    "source_url": manifest[item["sample_id"]]["source_url"],
                    "score": item["score"],
                    "detail": item["detail"],
                    "reference": fig_ref_by_sid.get(item["sample_id"], "README.md"),
                    "verification": verifications[item["sample_id"]],
                }
                for item in locked["selections"][method_name]
            ]
            for method_name in ("baseline", "proposed", "proposed_lowconf")
        },
    }

    # Render summary bar chart
    comp_chart_path = figures_dir / "fig06_method_comparison.png"
    draw_comparison_chart(summary, comp_chart_path)
    summary["comparison_chart"] = "evidence/figures/fig06_method_comparison.png"

    summary_json_path = ROOT_DIR / "work" / "pool_verification_summary.json"
    with open(summary_json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    # 8. Console report
    print("=== PHASE 75-100: POOL VERIFICATION & VISUALIZATION COMPLETE ===")
    print(
        f"Full pool base rate (oracle) : {pool_verified}/{total_pool} = {summary['pool_oracle_stats']['verified_rate_pct']:.2f}% "
        f"(missed boxes: {pool_missed_small_boxes}/{pool_total_small_boxes})"
    )
    print(f"baseline (seed=16)           : {m_base['fraction']} = {m_base['rate_pct']:.1f}%")
    print(
        f"baseline (10 seeds 16..25)   : mean {b10_stats['mean_hits']:.2f}/{k} = {b10_stats['mean_rate_pct']:.2f}% "
        f"± {b10_stats['stdev_rate_pp_sample']:.2f} pp (range {b10_stats['min_fraction']}–{b10_stats['max_fraction']})"
    )
    print(
        f"proposed (ResNet18 cosine)   : {m_prop['fraction']} = {m_prop['rate_pct']:.1f}% "
        f"({diffs_pp['proposed_vs_baseline_seed16_pp']:+.1f} pp vs seed=16 | "
        f"{diffs_pp['proposed_vs_baseline_10seed_mean_pp']:+.1f} pp vs 10-seed mean)"
    )
    print(
        f"proposed_lowconf (bonus)     : {m_lowc['fraction']} = {m_lowc['rate_pct']:.1f}% "
        f"({diffs_pp['proposed_lowconf_vs_baseline_seed16_pp']:+.1f} pp vs seed=16 | "
        f"{diffs_pp['proposed_lowconf_vs_proposed_pp']:+.1f} pp vs proposed)"
    )
    print(f"\nExported:")
    print(f"  - {selected_csv_path}")
    print(f"  - {bonus_csv_path}")
    print(f"  - {summary_json_path}")
    print(f"  - {comp_chart_path}")
    for fig_item in figure_manifest:
        print(
            f"  - A/{fig_item['path_from_A']} "
            f"(verified={str(fig_item['verified']).lower()}, share_allowed={fig_item['share_allowed']}, {fig_item['license_short']})"
        )


if __name__ == "__main__":
    main()
