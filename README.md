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

Download the archive and extract it inside the repository root so that the following paths exist:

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
experiment_logs/                            # Raw JSONL experiment results (paper runs)
data/reference_results/                     # Complete raw JSONL results of the paper's runs
                                            # (July 2025, old experiment_results_all layout)
```

> `experiment_logs/` contains the raw results of the paper's runs and can be used to verify the
> collection pipeline without re-running the LLM experiments. `experiment_logs/` holds complete
> runs for LORE and recent (partial) runs for PolyBench/TSVC; the complete July 2025 paper runs
> for all three suites and all reported configurations are archived under
> `data/reference_results/experiment_results_all_2507/`. The final tables used in the paper are
> `compare_results/time_*_2508*.csv`.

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

## 7. Paper Experiment Settings

- **Benchmarks**: PolyBench (30, `EXTRALARGE_DATASET`), TSVC (84, default sizes, `__attribute__((pure))`
  dummy), LORE (49, manually set parameters).
- **Retrieval corpus**: 135,364 SCoPs synthesized with the parameter-driven method and optimized by
  a modified PLuTo 0.11.4.
- **Retrieval**: Elasticsearch 7.13.2, top-10 retrieved, 3 used as demonstrations.
- **Generation**: `K = 7` (6 candidates + final), `temperature = 0`.
- **Timing**: 5 runs after the first attempt; 120 s timeout for LOOPRAG codes, 600 s for baselines.
- **Correctness**: checksum + element-wise comparison over mutated initializations
  (mutation/coverage/differential testing).

## 8. Notes and Troubleshooting

- Timing is machine-sensitive. Use the same machine and pin CPU frequency if you compare numbers
  against the paper.
- LLM outputs are not fully deterministic even at `temperature=0`; expect run-to-run variance
  (the paper discusses this in Section 8 and Appendix G).
- `LOOPRAG.py` loads `ori_result/<benchmark>_ori_time.gcc-15.json`; run
  `count_oritime_and_checksum.py --compiler gcc-15` if that file is missing or stale.
- The retrieval corpus is large (578 MB); give Elasticsearch enough memory and disk.
- All scripts use paths relative to the repository root and are intended to run on Linux.
- The code is released for research purposes. The paper itself is CC-BY 4.0.
