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


def check_nonempty_dir(rel):
    """A directory check that also requires at least one entry (e.g. elem_results/)."""
    path = os.path.join(ROOT, rel)
    ok = os.path.isdir(path) and any(os.scandir(path))
    print(("OK   " if ok else "MISS ") + rel)
    return ok


def main():
    checks = []
    dir_checks = []
    checks.append("data/raw_data/benchmark/")
    for b in ("polybench", "tsvc", "lore"):
        checks.append(f"data/raw_data/benchmark/{'LORE_artificial' if b == 'lore' else b}/")
        checks.append(f"experiment_results/{b}/")
        # Element-wise checking references; required by --check_method both/checkelem.
        dir_checks.append(f"experiment_results/{b}/elem_results/")
    checks += [
        "data/raw_data/benchmark/polybench/utilities/polybench.c",
        "data/raw_data/benchmark/tsvc/cfiles/common.c",
        "data/raw_data/benchmark/tsvc/cfiles/dummy.c",
        "data/raw_data/benchmark/tsvc/cfiles/common_template.c",
        "data/raw_data/benchmark/LORE_artificial/lore.c",
        "data/raw_data/benchmark/LORE_artificial/lore.h",
    ]
    for b in ("polybench", "tsvc", "lore"):
        n = {"polybench": "30", "tsvc": "84", "lore": "49"}[b]
        checks += [
            f"data/raw_data/rag_{b}_{n}.json",
            f"data/raw_data/rag_{b}_{n}_ori.json",
            f"experiment_results/{b}/{b}_ori_time.gcc-15.json",
            f"experiment_results/{b}/{b}_pluto_time.gcc-15.json",
            f"experiment_results/{b}/time_{b}_250813.csv",
            f"experiment_results/{b}/logs/suffix_to_result_lists.json",
        ]
    checks += [
        "data/raw_data/looprag_135364.json",
        "data/raw_data/colagen_135364.json",
        "data/elemwise/polybench_init_25.json",
        "data/elemwise/set1d_init.json",
        "data/elemwise/lore_init_25.json",
        "experiment_results/polybench/pluto_code/",
        "experiment_results/tsvc/pluto_code/",
        "experiment_results/lore/pluto_code/",
        "experiment_results/polybench/reference_results/25081301/result_10120_25081301.jsonl",
        "log/__init__.py",
        "settings/mappings/mapping8.json",
        "deal_data/weighted_methods.java",
    ]
    for b in ("polybench", "tsvc", "lore"):
        for s in ("LAScore", "bm25", "weight"):
            checks.append(f"data/rag_result/{b}/rag_examples_looprag_{s}.json")
        for llm in ("2", "0"):
            for c in ("clang-20", "icx", "gcc-15"):
                checks.append(f"experiment_results/{b}/{b}_101{llm}0_250818.{c}.json")
    for b in ("polybench", "tsvc", "lore"):
        for c in ("gcc-15_graphite", "clang-20_polly", "clang-9"):
            checks.append(f"experiment_results/{b}/{b}_ori_time.{c}.json")
    checks += [
        "experiment_results/polybench/polybench_ori_time.cpf.json",
        "experiment_results/lore/lore_ori_time.cpf.json",
        "experiment_results/polybench/f2_polybench",
        "experiment_results/tsvc/f2_tsvc",
        "experiment_results/lore/f2_lore",
        "experiment_results/lore/f2_lore_newname",
    ]

    results = [check(c) for c in checks] + [check_nonempty_dir(c) for c in dir_checks]
    missing = sum(1 for ok in results if not ok)
    print(f"\n{len(results) - missing}/{len(results)} checks passed")
    if missing:
        print(f"{missing} required paths are missing; re-extract the Zenodo archives.")
        sys.exit(1)
    print("data layout OK")


if __name__ == "__main__":
    main()
