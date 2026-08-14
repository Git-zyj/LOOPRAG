#!/usr/bin/env python3
"""Create the Zenodo archives for the LOOPRAG data.

Used by scripts/package_zenodo.sh. Run from anywhere:
    python scripts/package_data.py [output_dir] [full_logs_zip]
"""

import argparse
import hashlib
import os
import shutil
import sys
import zipfile
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def add_dir(zf, rel):
    base = os.path.join(ROOT, rel)
    if not os.path.isdir(base):
        print(f"[skip] {rel} (not present)")
        return
    count = 0
    for cur, _dirs, files in os.walk(base):
        for name in files:
            full = os.path.join(cur, name)
            zf.write(full, os.path.relpath(full, ROOT))
            count += 1
    print(f"[add ] {rel} ({count} files)")


def add_files(zf, rels):
    """Add an explicit list of files (used for the corpus JSON files)."""
    count = 0
    for rel in rels:
        full = os.path.join(ROOT, rel)
        if not os.path.isfile(full):
            print(f"[skip] {rel} (not present)")
            continue
        zf.write(full, rel)
        count += 1
    print(f"[add ] {len(rels)} corpus files ({count} present)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", default="dist",
                        help="output directory for the archives (default: dist)")
    parser.add_argument("full_logs", nargs="?", default="",
                        help="optional path to experiment_results_all_2507.zip")
    args = parser.parse_args()

    os.makedirs(args.output, exist_ok=True)
    date_s = date.today().strftime("%Y%m%d")
    produced = []

    notices = os.path.join(ROOT, "LICENSES.md")
    if os.path.isfile(notices):
        dst = os.path.join(args.output, "LICENSES.md")
        shutil.copy2(notices, dst)
        produced.append(dst)
        print(f"[add ] LICENSES.md")

    def make(name, rels):
        path = os.path.join(args.output, name)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for rel in rels:
                add_dir(zf, rel)
        produced.append(path)
        print(f"[done] {path} ({os.path.getsize(path) / 1e6:.1f} MB)")

    make(f"looprag_benchmarks_{date_s}.zip", ["data/raw_data/benchmark"])

    corpus_files = [
        "data/raw_data/rag_polybench_30.json",
        "data/raw_data/rag_polybench_30_ori.json",
        "data/raw_data/rag_tsvc_84.json",
        "data/raw_data/rag_tsvc_84_ori.json",
        "data/raw_data/rag_lore_49.json",
        "data/raw_data/rag_lore_49_ori.json",
        "data/raw_data/looprag_135364.json",
        "data/raw_data/colagen_135364.json",
    ]
    path = os.path.join(args.output, f"looprag_corpora_{date_s}.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        add_files(zf, corpus_files)
    produced.append(path)
    print(f"[done] {path} ({os.path.getsize(path) / 1e6:.1f} MB)")

    make(f"looprag_results_{date_s}.zip", [
        "data/elemwise",
        "data/rag_result",
        "experiment_results",
        "figures_new",
    ])

    if args.full_logs and os.path.isfile(args.full_logs):
        dst = os.path.join(args.output, "optional_raw_paper_results")
        os.makedirs(dst, exist_ok=True)
        target = os.path.join(dst, os.path.basename(args.full_logs))
        shutil.copy2(args.full_logs, target)
        produced.append(target)
        print(f"[add ] optional_raw_paper_results/{os.path.basename(args.full_logs)}")

    sums = []
    for cur, _dirs, files in os.walk(args.output):
        for name in files:
            if name == "SHA256SUMS":
                continue
            full = os.path.join(cur, name)
            digest = hashlib.sha256()
            with open(full, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    digest.update(chunk)
            rel = os.path.relpath(full, args.output).replace(os.sep, "/")
            sums.append(f"{digest.hexdigest()}  {rel}")
    with open(os.path.join(args.output, "SHA256SUMS"), "w") as fh:
        fh.write("\n".join(sums) + "\n")

    print("\nUpload to Zenodo (keep SHA256SUMS with the archives):")
    for path in produced:
        rel = os.path.relpath(path, args.output).replace(os.sep, "/")
        print(f"  {rel}  ({os.path.getsize(path) / 1e6:.1f} MB)")
    print(f"\nAfter download, extract all archives at the repository root and run:")
    print("  python scripts/check_data.py")


if __name__ == "__main__":
    main()
