# LOOPRAG

LOOPRAG: Enhancing Loop Transformation Optimization with Retrieval-Augmented Large Language Models

This repository contains the code for reproducing the experiments in the ASPLOS 2026 paper
"LOOPRAG: Enhancing Loop Transformation Optimization with Retrieval-Augmented Large Language Models"
(DOI: [10.1145/3779212.3790183](https://doi.org/10.1145/3779212.3790183)).

LOOPRAG is a retrieval-augmented generation (RAG) framework that guides LLMs to apply
meaning-preserving loop transformations to C code. It retrieves similar loop examples from a
synthesized corpus of 135,364 SCoPs, prompts an LLM to generate optimized code, and validates
the generated code through compilation, checksum comparison, element-wise output comparison,
and timing feedback.

## 1. Overview and Workflow

```mermaid
flowchart LR
    A[Benchmark suites<br/>PolyBench / TSVC / LORE] --> B[Baseline measurement<br/>count_oritime_and_checksum.py<br/>count_plutotime.py<br/>count_checkelem.py]
    C[Retrieval corpus<br/>looprag_135364.json] --> D[Elasticsearch index<br/>insert_esdata.py]
    B --> E[LOOPRAG.py]
    D --> E
    E --> F[Retrieve 10 examples<br/>select 3 demonstrations]
    F --> G[Generate 6 candidates]
    G --> H[Compile + checksum +<br/>element-wise checking]
    H --> I[Time feedback +<br/>final generation]
    I --> J[Collect results<br/>collect_results.py]
```

Each benchmark item goes through:

1. **Retrieval** (optional, `--use_rag`): retrieve the top-10 example SCoPs from Elasticsearch with
   the loop-aware scoring (`LAScore`, the default), plain `bm25`, or the loop-feature weighted score
   (`weight`). Three of the retrieved examples are used as in-context demonstrations.
2. **First-round generation**: the LLM generates 6 candidate optimized codes (plus the final one,
   `K = 7` in total).
3. **Compilation feedback**: candidates that fail to compile are sent back to the LLM together with
   the compiler error message for one repair round.
4. **Equivalence checking**: each compiled candidate is executed, its checksum is compared with the
   original, and element-wise output comparison is performed on mutated initializations.
5. **Testing results + performance ranking feedback**: the passing/failing candidates and their
   measured times are fed back to the LLM to generate the final optimized code, which is re-validated.

## 2. Repository Layout

| Path | Purpose |
| --- | --- |
| `LOOPRAG.py` | Main experiment driver (CLI entry point): retrieval, generation, validation, logging. |
| `LOOPRAG_refinal.py` / `LOOPRAG_recheck.py` | Resume utilities (`--redo refinal` / `--redo recheck`). |
| `insert_esdata.py` | Builds the Elasticsearch retrieval index from a corpus JSON. |
| `count_oritime_and_checksum.py` | Measures original benchmark execution time and records checksums. |
| `count_plutotime.py` | Measures the PLuTo baseline execution time. |
| `count_checkelem.py` | Precomputes element-wise checking references. |
| `count_opttime.py` | Re-measures the selected optimized codes with other compilers (e.g., Clang, ICX). |
| `collect_results.py` | Merges original, PLuTo, and LOOPRAG timings into a CSV table. |
| `pluto_code_gen.py` | (Optional) regenerates PLuTo-optimized codes with a local Pluto installation. |
| `evaluation.ipynb` | Reproduces the paper figures and tables from the experiment outputs (Section 7). |
| `plcg/` | Submodule: the PLCG code synthesizer (ASPLOS26Summer) with its patched pluto_DA (Section 8). |
| `deal_data/` | Compilation/execution, retrieval, LLM, and prompt helper functions. |
| `log/` | JSON-logging helpers used by `LOOPRAG.py`. |
| `settings/mappings/mapping8.json` | Elasticsearch index mapping (custom code tokenizer + BM25 similarity). |
| `polybench/`, `tsvc/`, `lore/` | Benchmark source trees (data, see Section 4). |
| `data/` | Query sets, retrieval corpora, cached results (data, see Section 4). |
| `ori_result/`, `pluto_result/`, `compare_results/` | Cached baseline measurements and collected tables (data). |
| `experiment_logs/` | Raw JSONL results produced by `LOOPRAG.py` (data). |

## 3. Requirements

### Hardware / OS

- Linux (the experiments in the paper were run on Ubuntu 20.04.4).
- A multi-core x86-64 machine with at least 32 GB RAM (Elasticsearch needs to hold the corpus).

### Software

- Python 3.10 or newer.
- Elasticsearch **7.13.2** (other 7.x versions should also work) running at `http://localhost:9200`.
- GCC 15.1.0 (`gcc-15`) as the default compiler.
- Optional baseline compilers: Clang 20.1.4 (`clang-20`), Intel oneAPI (`icx`).
- Optional: PLuTo 0.11.4 to regenerate `data/pluto_code/` from source.

### Python packages

```bash
pip install numpy pandas openai elasticsearch
```

Compiler flags are configured in `deal_data/settings.py` (`COMPILER_OPTIONS`). If your toolchain
uses different executable names, adjust that dictionary.

## 4. Data

The repository intentionally does **not** track data files in Git. The dataset package is released
separately on Zenodo: **TODO: replace with the Zenodo DOI/URL**.

Package the data with:

```bash
./scripts/package_zenodo.sh dist                 # creates the Zenodo archives + SHA256SUMS
```

The script produces three archives (`looprag_benchmarks_*`, `looprag_corpora_*`,
`looprag_results_*`) and optionally includes the complete raw paper runs
(`experiment_results_all_2507.zip`) for the feedback analysis. Download them from Zenodo and
extract all archives inside the repository root so that the following paths exist:

```text
polybench/                          # PolyBench 4.2 source tree (30 kernels + utilities/)
tsvc/cfiles/                        # TSVC source kernels (84 kernels + common.c/dummy.c)
lore/LORE_artificial/               # LORE source kernels (49 kernels + lore.c/lore.h)
data/raw_data/rag_polybench_30.json          # PolyBench query set
data/raw_data/rag_polybench_30_ori.json      # PolyBench query set with original checksums/times
data/raw_data/rag_tsvc_84.json              # TSVC query set
data/raw_data/rag_tsvc_84_ori.json          # TSVC query set with original checksums/times
data/raw_data/rag_lore_49.json              # LORE query set
data/raw_data/rag_lore_49_ori.json          # LORE query set with original checksums/times
data/raw_data/looprag_135364.json           # LOOPRAG retrieval corpus (135,364 examples)
data/raw_data/colagen_135364.json           # COLA-Gen retrieval corpus (ablation)
data/elemwise/                              # Element-wise checking references
data/pluto_code/                            # PLuTo-optimized baseline codes
data/rag_result/                            # Precomputed retrieval results (for --rerag)
ori_result/                                 # Original benchmark timings per compiler
pluto_result/                               # PLuTo timings
compare_results/                            # Collected CSV tables
evaluation_results/                         # Re-measured timings for figures (250818 series)
experiment_logs/                            # Raw JSONL experiment results (paper runs)
data/reference_results/                     # One example raw result (polybench 081301)
```

The benchmark sources come from third-party projects and keep their own licenses:

- **PolyBench/C 4.2**: <http://polybench.sourceforge.net> (L.-N. Pouchet and T. Yuki).
- **TSVC**: <https://github.com/UoB-HPC/TSVC_2> (University of Bristol HPC Group, updated C
  version of the TSVC suite; originally D. Callahan, J. Dongarra, and A. Levine,
  *Supercomputing '88*).
- **LORE**: the authors' project website <https://vectorization.computer> (Z. Chen et al.,
  "LORE: A loop repository for the evaluation of compilers," IISWC 2017; the site may not always
  be reachable, an archival copy is available via the Wayback Machine).

Verify the extraction with `python scripts/check_data.py` (80 required paths).
The licensing of the package and its third-party components (PolyBench/TSVC/LORE and
PLuTo-derived outputs) is documented in [LICENSES.md](LICENSES.md), which is included in the
Zenodo upload.

> `experiment_logs/` contains the raw results of the paper's runs and can be used to verify the
> collection pipeline without re-running the LLM experiments. `data/reference_results/` keeps one
> example raw result (PolyBench run `081301`, experiment id `10120`) for reference; the final tables and figures used
> in the paper are reproduced from `compare_results/time_*_250813.csv` and
> `evaluation_results/*_250818.*.json` (see Section 7).

## 5. Configuration

### 5.1 LLM API keys

LLM calls are implemented in `deal_data/llm_response.py`. Never commit real API keys. Configure
them through environment variables:

```bash
export LOOPRAG_OPENAI_API_KEY="sk-..."       # gpt-4o (also honors OPENAI_API_KEY)
export LOOPRAG_OPENAI_BASE_URL="https://api.openai.com/v1"
export LOOPRAG_DEEPSEEK_API_KEY="sk-..."     # deepseek-v3 / deepseek-r1 (also honors DEEPSEEK_API_KEY)
export LOOPRAG_DEEPSEEK_BASE_URL="https://api.deepseek.com"
```

Model names used by the paper:

| `--llm` | model | notes |
| --- | --- | --- |
| `gpt-4o` | `gpt-4o-2024-08-06` | OpenAI |
| `deepseek-v3` | `deepseek-chat` | DeepSeek-V3 (deepseek-v3-0324 at paper time) |
| `deepseek-r1` | `deepseek-reasoner` | DeepSeek-R1 (not used in the paper) |

All generation uses `temperature=0`.

### 5.2 Elasticsearch

Start Elasticsearch first:

```bash
cd /path/to/elasticsearch
./bin/elasticsearch
```

## 6. Step-by-Step Reproduction

### 6.1 Smoke test (before anything expensive)

Run a single PolyBench item. If you do not have Elasticsearch running yet, use `--rerag` to reuse
the precomputed retrieval results in `data/rag_result/`:

```bash
python LOOPRAG.py \
  --benchmark polybench \
  --exec_id_list "[0]" \
  --use_rag --rerag \
  --scoring LAScore --reranking serial \
  --llm deepseek-v3 --index_name looprag
```

Without `--rerag`, the script queries Elasticsearch:

```bash
python LOOPRAG.py \
  --benchmark polybench \
  --exec_id_list "[0]" \
  --use_rag \
  --scoring LAScore --reranking serial \
  --llm deepseek-v3 --index_name looprag
```

### 6.2 Build the retrieval index

```bash
python insert_esdata.py \
  --file_path ./data/raw_data/looprag_135364.json \
  --index_name looprag \
  --mapping_file ./settings/mappings/mapping8.json
```

Build the COLA-Gen index for the corpus ablation:

```bash
python insert_esdata.py \
  --file_path ./data/raw_data/colagen_135364.json \
  --index_name colagen \
  --mapping_file ./settings/mappings/mapping8.json
```

> The script deletes and recreates the index if it already exists. Indexing 135k documents takes a
> few minutes; give Elasticsearch enough heap (`-Xms4g -Xmx4g` or more).

### 6.3 Baselines (optional, cached files are provided)

Original execution time and checksum baselines:

```bash
python count_oritime_and_checksum.py --benchmark polybench --compiler gcc-15
python count_oritime_and_checksum.py --benchmark tsvc      --compiler gcc-15
python count_oritime_and_checksum.py --benchmark lore      --compiler gcc-15
```

Other compilers: `clang-20`, `icx`, `graphite`, `polly`.

PLuTo baseline (needs `data/pluto_code/`):

```bash
python count_plutotime.py --benchmark polybench --compiler gcc-15
python count_plutotime.py --benchmark tsvc      --compiler gcc-15
python count_plutotime.py --benchmark lore      --compiler gcc-15
```

Element-wise checking references (needed only if `elem_results/` is missing):

```bash
python count_checkelem.py --benchmark polybench
python count_checkelem.py --benchmark tsvc
python count_checkelem.py --benchmark lore
```

### 6.4 Main LOOPRAG experiments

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

# Retrieval ablations (paper Table 6)
python LOOPRAG.py --benchmark polybench --use_rag \
  --scoring bm25 --reranking serial --llm deepseek-v3 --index_name looprag
python LOOPRAG.py --benchmark polybench --use_rag \
  --scoring weight --reranking serial --llm deepseek-v3 --index_name looprag

# Corpus ablation (paper Table 5): COLA-Gen corpus
python LOOPRAG.py --benchmark polybench --use_rag \
  --scoring LAScore --reranking serial --llm deepseek-v3 --index_name colagen
```

Repeat the same commands with `--benchmark tsvc` and `--benchmark lore`. Use `--exec_id_list "[0,1,2]"`
to run a small subset first. Use `--rerag` to reuse the retrieval results cached in
`data/rag_result/` and skip Elasticsearch.

### Correctness checking method (`--check_method`)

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
experiment_logs/<benchmark>/<MMDDHH>/log_<suffix>_<MMDDHH>.jsonl
experiment_logs/<benchmark>/<MMDDHH>/result_<suffix>_<MMDDHH>.jsonl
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

### 6.6 Collect results

```bash
python collect_results.py --benchmark polybench
python collect_results.py --benchmark tsvc
python collect_results.py --benchmark lore
```

Outputs are written to `compare_results/time_<benchmark>_<YYMMDD>.csv`. `collect_results.py`
merges the original (gcc/clang/icx) and PLuTo timings with the LOOPRAG candidate times for the
configurations it looks up; the exact suffix list is defined in the `options` list at the bottom
of the script.

## 7. Reproducing Paper Figures and Tables

[`evaluation.ipynb`](evaluation.ipynb) is the script used to compute the figures and tables of the
paper from the experiment outputs. It is an organized version of the revision notebook
(`looprag_full/revision/evaluation.ipynb`) with the data versions fixed to the ones used in the
paper.

### Requirements

```bash
pip install jupyter matplotlib
```

### Data used by the notebook

The notebook reads (all included in the dataset archive):

- `compare_results/time_<benchmark>_250813.csv` -- collected timing tables (`date = "250813"`)
- `evaluation_results/<benchmark>_101{0,2}0_250818.{clang-20,icx,clang-9,gcc-15}.json` --
  optimized-code timings re-measured on 250818 (`compilers_date = "250818"`)
- `ori_result/<benchmark>_ori_time.{gcc-15_graphite,clang-20_polly,clang-9,cpf}.json` --
  compiler baseline timings
- `experiment_logs/` -- raw JSONL results for the feedback analysis (Section 6.4.3)
- `evaluation_results/f2_<benchmark>` -- benchmark subsets for the per-benchmark speedup figure

### Run

Open the notebook with Jupyter and execute the cells top to bottom, or run it headlessly:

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
| `f6.2.3.png` | feedback improvement | 6.4.3 / Fig. 12 |

The printed tables (pass@k, average speedups, improvement ratios) correspond to the paper's
tables (Tables 1-7). The feedback numbers are computed from **all** runs recorded in
`experiment_logs`; they may shift slightly if runs are added or removed.

## 8. Corpus Synthesis (plcg submodule)

The synthesizer is integrated as a **git submodule**: `plcg/` points to the **PLCG** project
([github.com/Git-zyj/PLCG](https://github.com/Git-zyj/PLCG)), pinned to the `ASPLOS26Summer`
branch, which is the corpus-generation code of `v1.0.0` restructured so that its modified PLuTo
(`plcg/Compilers/pluto_DA`) is itself a submodule of upstream
[bondhugula/pluto](https://github.com/bondhugula/pluto) pinned to **0.11.4**
(commit `182dcaa`). The LOOPRAG-specific PLuTo modifications are kept as
`plcg/patches/pluto_DA.patch` and applied by a script.

The retrieval corpus `data/raw_data/looprag_135364.json` (135,364 examples) shipped with this
repository was synthesized by the PLCG `v1.0.0` pipeline:

1. `random_generation.py` (option 2) -- parameter-driven synthesis: 34,992 parameter
   combinations (loop depth, statement count, schedule, bounds, arrays, dependencies) x multiple
   random instances, following the paper's parameter-driven method (Section 4.1, Algorithm 1).
   Filenames encode the parameters, e.g. `4316312222_5`.
2. `code_generator.py` -- renders each parameter model as a PolyBench-style C program with an
   annotated SCoP (`#pragma scop` / `#pragma endscop`).
3. `loop_transformation_classifier/optimization_and_analysis.py` -- runs the modified PLuTo
   (`Compilers/pluto_DA`) with `-q --tile --parallel --custom-context --nocloogbacktrack` (the
   paper's PLuTo options; `--custom-context` is the modification for global-parameter handling)
   and stores the CLooG output plus the dataflow (`clan`/`candl`) report.
4. `loop_transformation_classifier/classifier.py` -- detects which loop transformations
   (tiling, interchange, skewing, fusion, distribution, shifting) were applied.
5. `loop_transformation_classifier/rag_preparation.py` -- selects examples that trigger
   valuable transformations (interchange/skewing/fusion/distribution/shifting, up to 4 per
   parameter combination) and builds the JSON corpus with fields
   `{filename, code, opt_code, info}`, where `info` is the per-statement loop-feature vector
   (schedule + array-index features) used by the Elasticsearch index and `weighted_methods.java`.

`Compilers/pluto_DA` at v1.0.0 is the exact modified PLuTo used to generate the optimized
versions in the corpus (verified: `--custom-context` is implemented in
`Compilers/pluto_DA/src/main.c`).

### Setting up the pluto submodule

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
2. applies `plcg/patches/pluto_DA.patch` (custom-context + zyj-debug diagnostics);
3. builds PLuTo (`./autogen.sh && ./configure && make`);
4. generates the multiprocessing-safe wrapper scripts from the freshly built
   `polycc`/`inscop` (see below), so no hard-coded paths are shipped.

The patch contains the complete set of modifications we identified against upstream pluto 0.11.4:

- `include/pluto/libpluto.h` -- new `customSchedule` and `customcontext` options
  (the committed v1.0.0 copy was missing a semicolon on `customcontext`; the patch fixes it);
- `src/main.c` -- `customScheduling()` (.trans file), `get_params_info()` (parameter bounds from
  `<file>.h`), the `--custom-schedule` / `--custom-context` CLI flags, and `[zyj-debug]`
  before/after transformation diagnostics;
- `src/pluto_codegen_if.c` -- turns context equalities into inequalities for the custom context;
- `src/program.c` -- polylib-format dependency/domain printing and option initialization;
- `src/constraints.c`, `src/framework.c` -- debug comments only;

The pipeline needs two extra wrapper scripts that are **not** part of the patch:

- `polycc_multiprocessing` -- the built `polycc` plus the multiprocessing delta
  (unique per-run temp files and `--tile/--nointratileopt/--innerpar/--nofuse/--maxfuse`
  option handling); paths are inherited from the `configure`-generated `polycc`;
- `inscop_multiprocessing` -- the multiprocessing-safe rewrite of `inscop`
  (unique `.body.c` temp file, include/init handling), which contains no absolute paths.

`setup_pluto_DA.sh` step 4 runs `plcg/scripts/make_multiprocessing_wrappers.py`, which derives
`polycc_multiprocessing` from the built `polycc` and writes `inscop_multiprocessing`.

### Reproducing the corpus

After `setup_pluto_DA.sh` succeeds, regenerate the corpus with:

```bash
cd plcg
./scripts/build_corpus.sh     # option-2 synthesis -> pluto_DA -> classification -> corpus
```

`build_corpus.sh` runs the four stages with consistent paths (this fixes the hard-coded
`/home/zyj/...` path that existed in the original `classifier.py`):

1. `random_generation.py --option 2` -- 34,992 parameter combinations x random instances;
2. `optimization_and_analysis.py -dp ./poly_code -op . -pp ./Compilers/pluto_DA` -- PLuTo
   optimization + dataflow reports;
3. `classifier.py --target_path .` -- loop-transformation detection;
4. `rag_preparation.py -dp . -op . -d looprag` -- corpus JSON (`looprag_<N>.json`).

Copy the produced `looprag_*.json` into `LOOPRAG/data/raw_data/`. Because generation is
randomized (seed 0) and depends on the compiler toolchain, a re-run reproduces the same
generation process and parameterization but not necessarily the byte-identical 135,364-file
set; the shipped corpus is the one used for the paper.

> The `plcg` submodule pins the `ASPLOS26Summer` branch of PLCG. Before the repository is cloned
> by others, push `plcg` (branch `ASPLOS26Summer`) to GitHub so the pinned commit is reachable.

## 9. Paper Experiment Settings

- **Benchmarks**: PolyBench (30, `EXTRALARGE_DATASET`), TSVC (84, default sizes, `__attribute__((pure))`
  dummy), LORE (49, manually set parameters).
- **Retrieval corpus**: 135,364 SCoPs synthesized with the parameter-driven method and optimized by
  a modified PLuTo 0.11.4.
- **Retrieval**: Elasticsearch 7.13.2, top-10 retrieved, 3 used as demonstrations.
- **Generation**: `K = 7` (6 candidates + final), `temperature = 0`.
- **Timing**: 5 runs after the first attempt; 120 s timeout for LOOPRAG codes, 600 s for baselines.
- **Correctness**: checksum + element-wise comparison over mutated initializations
  (mutation/coverage/differential testing).

## 10. Notes and Troubleshooting

- Timing is machine-sensitive. Use the same machine and pin CPU frequency if you compare numbers
  against the paper.
- LLM outputs are not fully deterministic even at `temperature=0`; expect run-to-run variance
  (the paper discusses this in Section 8 and Appendix G).
- `LOOPRAG.py` loads `ori_result/<benchmark>_ori_time.gcc-15.json`; run
  `count_oritime_and_checksum.py --compiler gcc-15` if that file is missing or stale.
- The retrieval corpus is large (578 MB); give Elasticsearch enough memory and disk.
- `--check_method checksum` skips the element-wise validation; use `both` (the default) when
  reproducing the paper's pass@k/validity numbers.
- All scripts use paths relative to the repository root and are intended to run on Linux.
- The code is released for research purposes. The paper itself is CC-BY 4.0.
