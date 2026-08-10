#!/usr/bin/env python3
"""Verify that the Zenodo data archive was extracted correctly.

Checks the data layout expected by the LOOPRAG pipeline. Run from the
repository root:  python scripts/check_data.py
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check(rel):
    ok = os.path.isfile(os.path.join(ROOT, rel)) or os.path.isdir(os.path.join(ROOT, rel))
    print(("OK   " if ok else "MISS ") + rel)
    return ok


def main():
    checks = []
    for b in ("polybench", "tsvc", "lore"):
        checks.append(f"{b}/")
    checks += [
        "polybench/utilities/polybench.c",
        "tsvc/cfiles/common.c",
        "tsvc/cfiles/dummy.c",
        "tsvc/cfiles/common_template.c",
        "lore/LORE_artificial/lore.c",
        "lore/LORE_artificial/lore.h",
    ]
    for b in ("polybench", "tsvc", "lore"):
        n = {"polybench": "30", "tsvc": "84", "lore": "49"}[b]
        checks += [
            f"data/raw_data/rag_{b}_{n}.json",
            f"data/raw_data/rag_{b}_{n}_ori.json",
            f"ori_result/{b}_ori_time.gcc-15.json",
            f"pluto_result/{b}_pluto_time.gcc-15.json",
            f"compare_results/time_{b}_250813.csv",
            f"experiment_logs/{b}/suffix_to_result_lists.json",
        ]
    checks += [
        "data/raw_data/looprag_135364.json",
        "data/raw_data/colagen_135364.json",
        "data/elemwise/polybench_init_25.json",
        "data/elemwise/set1d_init.json",
        "data/elemwise/lore_init_25.json",
        "data/pluto_code/polybench_pluto_code/pluto_code/",
        "data/pluto_code/tsvc_pluto_code/pluto_code/",
        "data/pluto_code/lore_pluto_code/pluto_code/",
        "data/reference_results/polybench/081301/result_10120_081301.jsonl",
        "log/__init__.py",
        "settings/mappings/mapping8.json",
        "deal_data/weighted_methods.java",
    ]
    for b in ("polybench", "tsvc", "lore"):
        for s in ("LAScore", "bm25", "weight"):
            checks.append(f"data/rag_result/{b}/rag_examples_looprag_{s}.json")
        for llm in ("2", "0"):
            for c in ("clang-20", "icx", "gcc-15"):
                checks.append(f"evaluation_results/{b}_101{llm}0_250818.{c}.json")
    for b in ("polybench", "tsvc", "lore"):
        for c in ("gcc-15_graphite", "clang-20_polly", "clang-9"):
            checks.append(f"ori_result/{b}_ori_time.{c}.json")
    checks += [
        "ori_result/polybench_ori_time.cpf.json",
        "ori_result/lore_ori_time.cpf.json",
        "evaluation_results/f2_polybench",
        "evaluation_results/f2_tsvc",
        "evaluation_results/f2_lore",
    ]

    results = [check(c) for c in checks]
    missing = sum(1 for ok in results if not ok)
    print(f"\n{len(results) - missing}/{len(results)} checks passed")
    if missing:
        print(f"{missing} required paths are missing; re-extract the Zenodo archives.")
        sys.exit(1)
    print("data layout OK")


if __name__ == "__main__":
    main()
