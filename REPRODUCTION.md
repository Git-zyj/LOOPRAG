# LOOPRAG Reproduction Guide

This guide describes how to reproduce the experiments and the retrieval corpus of the LOOPRAG
paper (ASPLOS 2026, DOI: 10.1145/3779212.3790183). See [README.md](README.md) for a project
overview, repository layout, and configuration details.

Two reproduction paths are covered:

- **Experiment reproduction** (default): reproduce the retrieval-augmented
  loop-transformation optimization results (Sections 2-7).
- **Corpus reproduction** (optional): regenerate the synthesized retrieval corpus with the
  `plcg` pipeline (Section 8).

## 1. Prerequisites

- A Linux host with Docker. The provided `Dockerfile` builds the complete runtime (Python 3.10,
  GCC 15, Clang 20, Elasticsearch, and all Python dependencies).
- LLM API access for the models used in the paper:
  - DeepSeek: set `LOOPRAG_DEEPSEEK_API_KEY` (model `deepseek-chat`)
  - OpenAI: set `LOOPRAG_OPENAI_API_KEY` (model `gpt-4o-2024-08-06`)

  Keys can be passed to the container with `-e` or exported inside it.

## 2. Get the code and data

Clone the repository, including the `plcg` submodule:

```bash
git clone <repository-url> looprag
cd looprag
git submodule update --init --recursive
```

Download the data archives from Zenodo (`looprag_benchmarks_*`, `looprag_corpora_*`,
`looprag_results_*`) and extract them at the repository root so that the paths listed in README
Section 4 exist (benchmark source trees, query sets, retrieval corpora, and experiment results).
The data package is intentionally not tracked in Git.

Verify the layout:

```bash
python3 scripts/check_data.py
```

All 88 checks must pass. If `experiment_results/<benchmark>/elem_results/` is missing (three
failed checks), restore these files from the data package or generate them with
`count_checkelem.py` (see Section 5). Until then, use `--check_method checksum` for
validation-focused reproduction.

The raw result files in `experiment_results/<benchmark>/logs/` are the paper's runs and can be
used to verify the collection pipeline without re-running the LLM experiments.
`experiment_results/polybench/reference_results/25081301/` keeps one example raw result (PolyBench
run `25081301`, experiment id `10120`); the final tables and figures used in the paper are
reproduced from `experiment_results/<benchmark>/time_<benchmark>_250813.csv` and
`experiment_results/<benchmark>/<benchmark>_*_250818.*.json` (see Section 7).

## 3. Build and enter the environment

```bash
docker build -t looprag .
docker run --rm -it \
  -v "$PWD":/workspace/LOOPRAG \
  -w /workspace/LOOPRAG \
  -e LOOPRAG_DEEPSEEK_API_KEY=sk-... \
  --ulimit nofile=65535:65535 \
  looprag bash
```

All steps below run inside this container.

## 4. Retrieval setup

Two options:

- **Fast path (recommended for validation)**: reuse the precomputed retrieval results shipped in
  `data/rag_result/` by adding `--rerag` to every `LOOPRAG.py` command. No Elasticsearch is
  needed.
- **Full path**: start Elasticsearch and build the indexes:

  ```bash
  ./scripts/start_elasticsearch.sh &    # wait until "started" appears in the log
  ./scripts/run_index.sh
  ```

  `run_index.sh` runs `insert_esdata.py` for both the `looprag` and `colagen` corpora. The same
  can be done directly:

  ```bash
  python insert_esdata.py \
    --file_path ./data/raw_data/looprag_135364.json \
    --index_name looprag \
    --mapping_file ./settings/mappings/mapping8.json
  python insert_esdata.py \
    --file_path ./data/raw_data/colagen_135364.json \
    --index_name colagen \
    --mapping_file ./settings/mappings/mapping8.json
  ```

  The script deletes and recreates the index if it already exists. Indexing 135k documents takes
  a few minutes; give Elasticsearch enough heap (`-Xms4g -Xmx4g` or more). On the host, set
  `sysctl -w vm.max_map_count=262144` once if Elasticsearch fails to start.

## 5. Baselines (optional)

The data package includes the paper's original and PLuTo timings (`*_ori_time.*.json`,
`*_pluto_time.*.json`, `time_*_250813.csv`). Re-measure them only if you need timings on your
own machine:

```bash
python count_oritime_and_checksum.py --benchmark polybench --compiler gcc-15
python count_oritime_and_checksum.py --benchmark tsvc      --compiler gcc-15
python count_oritime_and_checksum.py --benchmark lore      --compiler gcc-15
```

Other compilers: `clang-20`, `icx`, `graphite`, `polly`.

PLuTo baseline (needs `experiment_results/<benchmark>/pluto_code/`):

```bash
python count_plutotime.py --benchmark polybench --compiler gcc-15
python count_plutotime.py --benchmark tsvc      --compiler gcc-15
python count_plutotime.py --benchmark lore      --compiler gcc-15
```

Element-wise checking references (needed only if `experiment_results/<benchmark>/elem_results/`
is missing):

```bash
python count_checkelem.py --benchmark polybench
python count_checkelem.py --benchmark tsvc
python count_checkelem.py --benchmark lore
```

Note: `count_checkelem.py` compiles and executes every kernel with all mutated initializations
at the `EXTRALARGE_DATASET` size and takes several hours per suite. For quick validation use
`--check_method checksum` instead.

## 6. Run the experiments

### 6.1 Automated pipeline

The complete flow (index -> baselines -> experiments -> collection -> figures) is orchestrated
by a master script that runs one sub-script per stage:

```bash
./scripts/run_all.sh                    # full pipeline (index requires Elasticsearch)
./scripts/run_all.sh --rerag            # reuse cached retrieval; skip Elasticsearch
./scripts/run_all.sh --only looprag --exec-id-list "[0,1,2]" --check-method checksum
./scripts/run_all.sh --skip check,index,looprag      # baselines + collection only
```

| stage | sub-script | command it runs |
| --- | --- | --- |
| `check` | `scripts/check_data.py` | verify the extracted data layout |
| `index` | `scripts/run_index.sh` | `insert_esdata.py` for the `looprag` and `colagen` corpora |
| `baseline_ori` | `scripts/run_baseline_ori.sh` | `count_oritime_and_checksum.py` over compilers x datasets |
| `baseline_pluto` | `scripts/run_baseline_pluto.sh` | `count_plutotime.py` |
| `baseline_checkelem` | `scripts/run_baseline_checkelem.sh` | `count_checkelem.py` |
| `looprag` | `scripts/run_looprag_experiments.sh` | the `LOOPRAG.py` configurations below |
| `collect` | `scripts/run_collect.sh` | `collect_results.py` |
| `figures` | `scripts/run_collect.sh --evaluate` | execute `evaluation.ipynb` |

Common options: `--rerag` (reuse `data/rag_result/`), `--exec-id-list "[0,1,2]"` (small subset),
`--check-method checksum` (faster validation), `--sleep 0` (disable the 60 s pause between
original-baseline runs). Each sub-script can also be invoked directly.

### 6.2 Smoke test

Run a single PolyBench item. If Elasticsearch is not running, use `--rerag` to reuse the
precomputed retrieval results in `data/rag_result/`:

```bash
python LOOPRAG.py \
  --benchmark polybench \
  --exec_id_list "[0]" \
  --use_rag --rerag --check_method checksum \
  --scoring LAScore --reranking serial \
  --llm deepseek-v3 --index_name looprag
```

Without `--rerag`, the script queries Elasticsearch:

```bash
python LOOPRAG.py \
  --benchmark polybench \
  --exec_id_list "[0]" \
  --use_rag --check_method checksum \
  --scoring LAScore --reranking serial \
  --llm deepseek-v3 --index_name looprag
```

### 6.3 Main configurations

The paper's main setting is the loop-aware retrieval (`LAScore`) with the LOOPRAG corpus and
`K = 7` generated codes. For each benchmark:

```bash
# Main setting: LAScore + looprag corpus + DeepSeek-V3
python LOOPRAG.py --benchmark polybench --use_rag \
  --scoring LAScore --reranking serial --llm deepseek-v3 --index_name looprag

# Same with GPT-4
python LOOPRAG.py --benchmark polybench --use_rag \
  --scoring LAScore --reranking serial --llm gpt-4o --index_name looprag

# No-retrieval baseline
python LOOPRAG.py --benchmark polybench --llm deepseek-v3
python LOOPRAG.py --benchmark polybench --llm gpt-4o

# Retrieval ablations
python LOOPRAG.py --benchmark polybench --use_rag \
  --scoring bm25 --reranking serial --llm deepseek-v3 --index_name looprag
python LOOPRAG.py --benchmark polybench --use_rag \
  --scoring weight --reranking serial --llm deepseek-v3 --index_name looprag

# Corpus ablation: COLA-Gen corpus
python LOOPRAG.py --benchmark polybench --use_rag \
  --scoring LAScore --reranking serial --llm deepseek-v3 --index_name colagen
```

Repeat the same commands with `--benchmark tsvc` and `--benchmark lore`. Use
`--exec_id_list "[0,1,2]"` to run a small subset first. Use `--rerag` to reuse the retrieval
results cached in `data/rag_result/` and skip Elasticsearch.

### 6.4 Correctness checking method

Every generated candidate is validated after compilation. The validation method is selected with
`--check_method`:

| value | validation | cost |
| --- | --- | --- |
| `both` (default) | checksum + element-wise comparison | most expensive, full paper workflow |
| `checksum` | checksum comparison only | faster; skips element-wise runs |
| `checkelem` | element-wise comparison only | checksum is not enforced |

Use `both` for a full-fidelity reproduction of the paper. If runtime is a concern, `checksum` is a
reasonable approximation: it validates the checksum of the output arrays and measures timing,
skipping the element-wise recompilation/execution passes.

Results are written to:

```text
experiment_results/<benchmark>/logs/<YYMMDDHH>/log_<suffix>_<YYMMDDHH>.jsonl
experiment_results/<benchmark>/logs/<YYMMDDHH>/result_<suffix>_<YYMMDDHH>.jsonl
```

The suffix encodes the run configuration:

| position | field | values |
| --- | --- | --- |
| 1 | `use_rag` | `0` no / `1` yes |
| 2 | `reranking` | `0` serial / `1` hybrid |
| 3 | `scoring` | `0` bm25 / `1` LAScore / `2` weight |
| 4 | `llm` | `0` gpt-4o / `1` deepseek-r1 / `2` deepseek-v3 |
| 5 | `index_name` | `0` looprag / `1` colagen |

For example, `10120` = RAG + serial + LAScore + deepseek-v3 + looprag.

### 6.5 Resume utilities

Regenerate only the final candidate from an existing result:

```bash
python LOOPRAG.py --benchmark polybench --use_rag --rerag \
  --scoring LAScore --reranking serial --llm deepseek-v3 --index_name looprag \
  --redo refinal
```

Recheck compilation, equivalence, and timing for the candidates in an existing result:

```bash
python LOOPRAG.py --benchmark polybench --use_rag --rerag \
  --scoring LAScore --reranking serial --llm deepseek-v3 --index_name looprag \
  --redo recheck
```

## 7. Collect results and figures

```bash
python collect_results.py --benchmark polybench
python collect_results.py --benchmark tsvc
python collect_results.py --benchmark lore
```

Outputs are written to `experiment_results/<benchmark>/time_<benchmark>_<YYMMDD>.csv`.
`collect_results.py` merges the original (gcc/clang/icx) and PLuTo timings with the LOOPRAG
candidate times for the configurations it looks up; the exact suffix list is defined in the
`options` list at the bottom of the script.

[`evaluation.ipynb`](evaluation.ipynb) computes the figures and tables of the paper from the
experiment outputs, with the data versions fixed to the ones used in the paper. It reads:

- `experiment_results/<benchmark>/time_<benchmark>_250813.csv` -- collected timing tables
- `experiment_results/<benchmark>/<benchmark>_101{0,2}0_250818.{clang-20,icx,clang-9,gcc-15}.json`
  -- optimized-code timings re-measured on 250818
- `experiment_results/<benchmark>/<benchmark>_ori_time.{gcc-15_graphite,clang-20_polly,clang-9,cpf}.json`
  -- compiler baseline timings
- `experiment_results/<benchmark>/logs/` -- raw JSONL results for the feedback analysis
- `experiment_results/<benchmark>/f2_<benchmark>` -- benchmark subsets for the per-benchmark
  speedup figure

Run it with Jupyter or headlessly:

```bash
jupyter nbconvert --to notebook --execute evaluation.ipynb --output evaluation_executed.ipynb
```

Figures are written to `figures_new/`:

| file | content | paper section |
| --- | --- | --- |
| `f6.1.1.png` | % faster than base LLMs | 6.1.2 / Fig. 7 |
| `f6.1.1+.png` | per-benchmark speedups (log2) | Fig. 2 style |
| `f6.1.2.png` | % faster vs compilers (Graphite/Polly/ICX/Perspective) | 6.1.1 / Fig. 6 |
| `f6.3.png` | % faster than PLuTo | 6.3 / Fig. 8 |
| `f6.2.1.png` | LOOPRAG corpus vs COLA-Gen corpus | 6.4.1 / Fig. 10 |
| `f6.2.2.png` | loop-aware vs BM25 / Weighted Score | 6.4.2 / Fig. 11 |
| `f6.2.3.png` | feedback improvement | 6.5.3 / Fig. 12 |

The printed tables (pass@k, average speedups, improvement ratios) correspond to the paper's
tables (Tables 1-7). The feedback numbers are computed from **all** runs recorded in
`experiment_results/<benchmark>/logs/`; they may shift slightly if runs are added or removed.

## 8. Reproducing the retrieval corpus (optional)

The corpus shipped in `data/raw_data/looprag_135364.json` was synthesized with the `plcg`
pipeline (README Section 6). The synthesizer is a git submodule pinned to the `ASPLOS26Summer`
branch of the PLCG project; its modified PLuTo (`plcg/Compilers/pluto_DA`) is upstream pluto
0.11.4 with the LOOPRAG modifications in `plcg/patches/pluto_DA.patch`.

Set up and build the modified PLuTo:

```bash
git submodule update --init --recursive          # from the repository root
cd plcg
./scripts/setup_pluto_DA.sh                      # patch + deps + build
```

`setup_pluto_DA.sh`:

1. initializes the nested pluto 0.11.4 dependencies (`clan`/`candl`/`cloog-isl`/`isl`/...);
   some of the pinned commits live on `repo.or.cz` and are no longer advertised, so if the
   fetch fails the script falls back to the vendored snapshot
   `plcg/third_party/pluto_DA_deps.tar.gz`;
2. applies `plcg/patches/pluto_DA.patch` (the custom-context modification and diagnostics);
3. builds PLuTo (`./autogen.sh && ./configure && make`);
4. generates the multiprocessing-safe wrapper scripts from the freshly built `polycc`/`inscop`,
   so no hard-coded paths are shipped.

The patch contains the complete set of modifications relative to upstream pluto 0.11.4:

- `include/pluto/libpluto.h` -- new `customSchedule` and `customcontext` options;
- `src/main.c` -- `customScheduling()` (.trans file), `get_params_info()` (parameter bounds from
  `<file>.h`), the `--custom-schedule` / `--custom-context` CLI flags, and before/after
  transformation diagnostics;
- `src/pluto_codegen_if.c` -- turns context equalities into inequalities for the custom context;
- `src/program.c` -- polylib-format dependency/domain printing and option initialization;
- `src/constraints.c`, `src/framework.c` -- debug comments only.

After `setup_pluto_DA.sh` succeeds, regenerate the corpus with:

```bash
cd plcg
./scripts/build_corpus.sh --gen-option 1    # smoke test: small single-threaded subset
./scripts/build_corpus.sh                   # full corpus (default: --gen-option 2)
```

`build_corpus.sh` runs the four stages (using absolute paths derived from the
repository root):

1. `random_generation.py --option "$GEN_OPTION"` -- parameter-driven synthesis; the full
   paper-scale run is option 2 (349,920 parameter combinations x random instances);
2. `optimization_and_analysis.py -dp "$ROOT/poly_code" -op "$ROOT" -pp "$ROOT/Compilers/pluto_DA"`
   -- PLuTo optimization + dataflow reports;
3. `classifier.py --target_path "$ROOT"` (run from inside `loop_transformation_classifier/`)
   -- loop-transformation detection;
4. `rag_preparation.py -dp "$ROOT" -op "$ROOT" -d looprag` -- corpus JSON (`looprag_<N>.json`).

Copy the produced `looprag_*.json` into `LOOPRAG/data/raw_data/`. Because generation is
randomized (seed 0) and depends on the compiler toolchain, a re-run reproduces the same
generation process and parameterization but not necessarily the byte-identical 135,364-file
set; the shipped corpus is the one used for the paper.

Notes:

- The full run is intended for one-off regeneration, not quick validation.
- `--gen-option` selects the `random_generation.py` synthesis mode: `1` runs a small
  single-threaded subset (use it for smoke tests), `2` runs the full paper-scale
  synthesis (the default).
- To smoke-test the pipeline on a few files: copy several `.c` files from `poly_code/` together
  with their matching `.h` files into a small directory, then run the three stages with absolute
  paths: `optimization_and_analysis.py -dp <dir> -op <out> -pp Compilers/pluto_DA`,
  `classifier.py --target_path <out>` (from inside `loop_transformation_classifier/`), and
  `rag_preparation.py -dp <out> -op <out> -d looprag`.
- PLuTo occasionally aborts on some generated inputs (e.g. `Assertion '0' failed` in
  `pluto_detect_transformation_properties`). This is a known PLuTo limitation: the
  affected input simply yields no optimized code and is skipped. Later stages only
  process codes that were optimized successfully, so a few aborted inputs are expected
  and do not indicate an error. Random synthesis may likewise skip a few parameter
  combinations that cannot satisfy the dependency constraints ("No available
  dependence ..." messages).
- The corpus JSON is written as `looprag_<N>.json`, where `<N>` is the number of
  examples in the corpus (not a run counter). Stale empty files from interrupted runs
  are removed automatically on the next run.
- `rag_preparation.py` keeps at most four examples per parameter combination
  (deduplicated by the originating parameter file), preferring examples with valuable
  loop transformations.

## 9. Paper experiment settings

- **Benchmarks**: PolyBench (30, `EXTRALARGE_DATASET`), TSVC (84, default sizes,
  `__attribute__((pure))` dummy), LORE (49, manually set parameters).
- **Retrieval corpus**: 135,364 SCoPs synthesized with the parameter-driven method and optimized
  by a modified PLuTo 0.11.4.
- **Retrieval**: Elasticsearch 7.13.2, top-10 retrieved, 3 used as demonstrations.
- **Generation**: `K = 7` (6 candidates + final), `temperature = 0`.
- **Timing**: 5 runs after the first attempt; 120 s timeout for LOOPRAG codes, 600 s for
  baselines.
- **Correctness**: checksum + element-wise comparison over mutated initializations
  (mutation/coverage/differential testing).

## 10. Notes and troubleshooting

- Timing is machine-sensitive. Use the same machine and pin CPU frequency if you compare numbers
  against the paper.
- LLM outputs are not fully deterministic even at `temperature=0`; expect run-to-run variance
  (the paper discusses this in Section 8 and Appendix G).
- `LOOPRAG.py` loads `experiment_results/<benchmark>/<benchmark>_ori_time.gcc-15.json`; run
  `count_oritime_and_checksum.py --compiler gcc-15` if that file is missing or stale.
- The retrieval corpus is large (578 MB); give Elasticsearch enough memory and disk.
- `--check_method checksum` skips the element-wise validation; use `both` (the default) when
  reproducing the paper's pass@k/validity numbers.
- All scripts use paths relative to the repository root and are intended to run on Linux.
- The code is released for research purposes. The paper itself is CC-BY 4.0.
