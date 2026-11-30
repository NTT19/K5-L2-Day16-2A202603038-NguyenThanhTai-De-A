#!/usr/bin/env python3
"""
Phase 1 (Person 1) — Data Download, Rights Check, Hard dev/pool Split & Manifest Export
Track A: Mining missed small-person images from COCO 2017 Validation.

Uses only Python standard library so anyone (Person 1, Person 2, or grader) can run it
immediately without heavy dependencies.

Outputs:
  - data_local/annotations/instances_val2017.json  (cached raw COCO val2017 annotations)
  - data_local/images/dev/<sample_id>.jpg          (40 dev images)
  - data_local/images/pool/<sample_id>.jpg         (160 pool images)
  - A/data_manifest.csv                            (16-column UTF-8 manifest)
  - work/dev_gt.json                               (GT person boxes for dev ONLY -> safe for Person 2)
  - work/pool_metadata.csv                         (pool image list WITHOUT labels -> safe for Person 2)
  - locked/pool_gt_LOCKED.json                     (GT person boxes for pool -> LOCKED until verification!)
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import hashlib
import json
import random
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

COCO_ANN_ZIP_URL = "http://images.cocodataset.org/annotations/annotations_trainval2017.zip"
COCO_VAL_JSON_MEMBER = "annotations/instances_val2017.json"

# Creative Commons licenses in COCO 2017:
# NoDerivs (by-nd, by-nc-nd) do NOT allow sharing modified/annotated images (e.g. drawing boxes),
# so we mark share_allowed='no' while keeping rights_status='allowed' for internal lab evaluation.
NO_DERIVS_SUBSTRINGS = ("by-nd", "by-nc-nd")

MANIFEST_COLUMNS = [
    "sample_id",
    "source_name",
    "source_url",
    "source_version",
    "source_item_id",
    "access_date",
    "license_ref",
    "rights_status",
    "approved_use",
    "rights_checked_on",
    "rights_checked_by",
    "share_allowed",
    "transformations",
    "checksum",
    "role",
    "group_id",
]


def download_file(url: str, dest: Path, timeout: int = 30) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Day16-TrackA-Lab/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(dest, "wb") as f:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            f.write(chunk)


def ensure_coco_annotations(ann_json_path: Path) -> Path:
    if ann_json_path.exists():
        print(f"[INFO] Using cached annotations: {ann_json_path}")
        return ann_json_path

    zip_path = ann_json_path.parent / "annotations_trainval2017.zip"
    print(f"[INFO] Downloading COCO 2017 annotations (~241 MB) from {COCO_ANN_ZIP_URL} ...")
    download_file(COCO_ANN_ZIP_URL, zip_path, timeout=120)

    print(f"[INFO] Extracting {COCO_VAL_JSON_MEMBER} ...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        with zf.open(COCO_VAL_JSON_MEMBER) as src, open(ann_json_path, "wb") as dst:
            dst.write(src.read())

    zip_path.unlink(missing_ok=True)
    print(f"[INFO] Saved {ann_json_path} and removed zip archive.")
    return ann_json_path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 64), b""):
            h.update(chunk)
    return f"sha256:{h.hexdigest()}"


def classify_rights(license_url: str) -> tuple[str, str]:
    """Return (rights_status, share_allowed) based on COCO license URL."""
    url = (license_url or "").strip().lower()
    if not url:
        return ("review", "no")
    if any(token in url for token in NO_DERIVS_SUBSTRINGS):
        return ("allowed", "no")
    if "creativecommons.org" in url or "flickr.com/commons/usage" in url or "usa.gov" in url:
        return ("allowed", "yes")
    return ("review", "review")


def download_one_image(task: tuple[dict, Path]) -> tuple[int, Path | None, str | None]:
    img_info, dest = task
    img_id = img_info["id"]
    url = img_info.get("coco_url") or ""
    if dest.exists() and dest.stat().st_size > 0:
        return (img_id, dest, None)
    try:
        download_file(url, dest, timeout=30)
        return (img_id, dest, None)
    except Exception as exc:
        if dest.exists():
            dest.unlink(missing_ok=True)
        return (img_id, None, str(exc))


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare COCO 2017 val subset for Day 16 Track A")
    parser.add_argument("--seed", type=int, default=16, help="Random seed for sampling and split")
    parser.add_argument("--num-dev", type=int, default=40, help="Number of dev images")
    parser.add_argument("--num-pool", type=int, default=160, help="Number of pool images")
    parser.add_argument("--checked-by", type=str, default="Nguoi-1", help="Reviewer name for rights_checked_by")
    parser.add_argument("--workers", type=int, default=12, help="Parallel download threads")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    data_local = repo_root / "data_local"
    ann_json_path = data_local / "annotations" / "instances_val2017.json"
    work_dir = repo_root / "work"
    locked_dir = repo_root / "locked"
    manifest_path = repo_root / "A" / "data_manifest.csv"

    work_dir.mkdir(parents=True, exist_ok=True)
    locked_dir.mkdir(parents=True, exist_ok=True)

    ensure_coco_annotations(ann_json_path)

    print("[INFO] Parsing instances_val2017.json ...")
    with open(ann_json_path, "r", encoding="utf-8") as f:
        coco = json.load(f)

    licenses_by_id = {lic["id"]: lic.get("url", "") for lic in coco.get("licenses", [])}
    person_cat_ids = {c["id"] for c in coco.get("categories", []) if c.get("name") == "person"}
    assert len(person_cat_ids) == 1, f"Expected 1 person category, got {person_cat_ids}"
    person_cat_id = next(iter(person_cat_ids))

    # Index person annotations by image_id
    person_anns_by_img: dict[int, list[dict]] = {}
    for ann in coco.get("annotations", []):
        if ann.get("category_id") == person_cat_id:
            person_anns_by_img.setdefault(ann["image_id"], []).append(
                {
                    "ann_id": ann["id"],
                    "bbox_xywh": ann["bbox"],  # [x, y, w, h]
                    "area": ann["area"],
                    "iscrowd": int(ann.get("iscrowd", 0)),
                }
            )

    # Deterministic shuffle of all 5000 COCO val2017 images
    all_images = sorted(coco["images"], key=lambda x: x["id"])
    rng = random.Random(args.seed)
    rng.shuffle(all_images)

    total_needed = args.num_dev + args.num_pool
    sampled = all_images[:total_needed]

    today = date.today().isoformat()

    # Check rights first; valid images get assigned to dev (first num_dev) then pool (rest)
    valid_records = []
    excluded_records = []
    for img in sampled:
        lic_url = licenses_by_id.get(img.get("license"), "")
        rights_status, share_allowed = classify_rights(lic_url)
        sample_id = f"coco-{img['id']:012d}"
        rec = {
            "img": img,
            "sample_id": sample_id,
            "license_ref": lic_url,
            "rights_status": rights_status,
            "share_allowed": share_allowed,
        }
        if rights_status == "allowed":
            valid_records.append(rec)
        else:
            rec["role"] = "excluded"
            excluded_records.append(rec)

    for idx, rec in enumerate(valid_records):
        rec["role"] = "dev" if idx < args.num_dev else "pool"

    # Download images in parallel
    download_tasks = []
    for rec in valid_records:
        dest = data_local / "images" / rec["role"] / f"{rec['sample_id']}.jpg"
        rec["local_path"] = dest
        download_tasks.append((rec["img"], dest))

    print(f"[INFO] Downloading {len(download_tasks)} COCO val2017 images with {args.workers} threads ...")
    failed_ids: dict[int, str] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for img_id, dest, err in ex.map(download_one_image, download_tasks):
            if err is not None:
                failed_ids[img_id] = err

    if failed_ids:
        print(f"[WARN] {len(failed_ids)} images failed to download and will be marked excluded.")

    manifest_rows = []
    dev_gt = {}
    pool_gt = {}
    pool_metadata_rows = []

    for rec in valid_records + excluded_records:
        img = rec["img"]
        sample_id = rec["sample_id"]
        role = rec["role"]
        checksum = ""

        if role != "excluded":
            if img["id"] in failed_ids:
                role = "excluded"
            else:
                checksum = sha256_file(rec["local_path"])

        manifest_rows.append(
            {
                "sample_id": sample_id,
                "source_name": "COCO 2017 Validation",
                "source_url": img.get("coco_url", ""),
                "source_version": "2017-val",
                "source_item_id": str(img["id"]),
                "access_date": today,
                "license_ref": rec["license_ref"],
                "rights_status": rec["rights_status"],
                "approved_use": "lab",
                "rights_checked_on": today,
                "rights_checked_by": args.checked_by,
                "share_allowed": rec["share_allowed"],
                "transformations": "none",
                "checksum": checksum,
                "role": role,
                "group_id": "unknown",
            }
        )

        gt_entry = {
            "sample_id": sample_id,
            "source_item_id": img["id"],
            "file_name": img["file_name"],
            "width": img["width"],
            "height": img["height"],
            "person_annotations": person_anns_by_img.get(img["id"], []),
        }

        if role == "dev":
            dev_gt[sample_id] = gt_entry
        elif role == "pool":
            pool_gt[sample_id] = gt_entry
            pool_metadata_rows.append(
                {
                    "sample_id": sample_id,
                    "source_item_id": img["id"],
                    "file_name": img["file_name"],
                    "coco_url": img.get("coco_url", ""),
                    "local_relpath": f"data_local/images/pool/{sample_id}.jpg",
                    "width": img["width"],
                    "height": img["height"],
                    "share_allowed": rec["share_allowed"],
                }
            )

    # Write A/data_manifest.csv
    with open(manifest_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_COLUMNS)
        writer.writeheader()
        writer.writerows(manifest_rows)

    # Write work/dev_gt.json (SAFE for Person 2)
    with open(work_dir / "dev_gt.json", "w", encoding="utf-8") as f:
        json.dump(dev_gt, f, indent=2, ensure_ascii=False)

    # Write work/pool_metadata.csv (NO LABELS — SAFE for Person 2)
    with open(work_dir / "pool_metadata.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "sample_id",
                "source_item_id",
                "file_name",
                "coco_url",
                "local_relpath",
                "width",
                "height",
                "share_allowed",
            ],
        )
        writer.writeheader()
        writer.writerows(pool_metadata_rows)

    # Write locked/pool_gt_LOCKED.json (LOCKED — DO NOT USE FOR RANKING!)
    with open(locked_dir / "pool_gt_LOCKED.json", "w", encoding="utf-8") as f:
        json.dump(pool_gt, f, indent=2, ensure_ascii=False)

    # Quick summary stats on DEV ONLY (never print pool label stats to avoid leakage!)
    dev_with_person = sum(1 for v in dev_gt.values() if len(v["person_annotations"]) > 0)
    dev_small_h32 = sum(
        1
        for v in dev_gt.values()
        if any(a["iscrowd"] == 0 and a["bbox_xywh"][3] < 32.0 for a in v["person_annotations"])
    )
    dev_small_area32 = sum(
        1
        for v in dev_gt.values()
        if any(a["iscrowd"] == 0 and a["area"] < 32.0 * 32.0 for a in v["person_annotations"])
    )
    dev_small_h48 = sum(
        1
        for v in dev_gt.values()
        if any(a["iscrowd"] == 0 and a["bbox_xywh"][3] < 48.0 for a in v["person_annotations"])
    )

    share_yes = sum(1 for r in manifest_rows if r["share_allowed"] == "yes" and r["role"] != "excluded")
    share_no = sum(1 for r in manifest_rows if r["share_allowed"] == "no" and r["role"] != "excluded")
    excluded_cnt = sum(1 for r in manifest_rows if r["role"] == "excluded")

    print("\n=== PHASE 1 COMPLETE ===")
    print(f"Manifest written : {manifest_path} ({len(manifest_rows)} rows)")
    print(f"  - dev          : {len(dev_gt)} images")
    print(f"  - pool         : {len(pool_gt)} images (GT LOCKED at locked/pool_gt_LOCKED.json)")
    print(f"  - excluded     : {excluded_cnt} images")
    print(f"  - share_allowed: yes={share_yes}, no={share_no} (NoDerivs CC licenses)")
    print("\nDEV-only ground-truth stats (pool labels kept locked):")
    print(f"  - dev images with >=1 person             : {dev_with_person}/{len(dev_gt)}")
    print(f"  - dev images with person height < 32 px  : {dev_small_h32}/{len(dev_gt)}")
    print(f"  - dev images with person area < 32x32 px : {dev_small_area32}/{len(dev_gt)}")
    print(f"  - dev images with person height < 48 px  : {dev_small_h48}/{len(dev_gt)}")


if __name__ == "__main__":
    main()
