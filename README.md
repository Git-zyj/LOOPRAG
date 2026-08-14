# LOOPRAG

LOOPRAG: Enhancing Loop Transformation Optimization with Retrieval-Augmented Large Language Models

This repository contains the code of the ASPLOS 2026 paper
"LOOPRAG: Enhancing Loop Transformation Optimization with Retrieval-Augmented Large Language Models"
(DOI: [10.1145/3779212.3790183](https://doi.org/10.1145/3779212.3790183)).

LOOPRAG is a retrieval-augmented generation (RAG) framework that guides LLMs to apply
meaning-preserving loop transformations to C code. It retrieves similar loop examples from a
synthesized corpus of 135,364 SCoPs, prompts an LLM to generate optimized code, and validates
the generated code through compilation, checksum comparison, element-wise output comparison,
and timing feedback.

> Step-by-step instructions for reproducing the experiments and the retrieval corpus are in
> [REPRODUCTION.md](REPRODUCTION.md). This README introduces the project; it does not repeat
> the reproduction workflow.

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
| `evaluation.ipynb` | Computes the paper figures and tables from the experiment outputs. |
| [REPRODUCTION.md](REPRODUCTION.md) | Step-by-step instructions for reproducing the experiments and the corpus. |
| `plcg/` | Submodule: the PLCG code synthesizer with its patched pluto_DA (corpus generation). |
| `deal_data/` | Compilation/execution, retrieval, LLM, and prompt helper functions. |
| `log/` | JSON-logging helpers used by `LOOPRAG.py`. |
| `settings/mappings/mapping8.json` | Elasticsearch index mapping (custom code tokenizer + BM25 similarity). |
| `data/raw_data/benchmark/` | Benchmark source trees (PolyBench / TSVC / LORE, see Section 4). |
| `data/` | Query sets, retrieval corpora, cached retrieval results (see Section 4). |
| `experiment_results/` | Per-benchmark experiment data: timings, tables, raw logs, generated codes (see Section 4). |
| `scripts/run_*.sh` | Bash orchestration of the experiment flow (see REPRODUCTION.md). |

## 3. Requirements

### Hardware / OS

- Linux (the experiments in the paper were run on Ubuntu 20.04.4).
- A multi-core x86-64 machine with at least 32 GB RAM (Elasticsearch needs to hold the corpus).

### Software

- Python 3.10 or newer.
- Elasticsearch **7.13.2** (other 7.x versions should also work) running at `http://localhost:9200`.
- GCC 15.1.0 (`gcc-15`) as the default compiler.
- Optional baseline compilers: Clang 20.1.4 (`clang-20`), Intel oneAPI (`icx`).
- Optional: PLuTo 0.11.4 to regenerate the PLuTo baseline codes from source.

### Python packages

```bash
pip install -r requirements.txt
```

Compiler flags are configured in `deal_data/settings.py` (`COMPILER_OPTIONS`). If your toolchain
uses different executable names, adjust that dictionary.

### Docker (recommended)

A `Dockerfile` is provided with the complete environment: Python 3.10, Elasticsearch 7.13.2,
GCC 15 (`gcc-15`), Clang 20 (`clang-20`), and the build tools needed by the `plcg` corpus
synthesizer. Intel `icx` is not installed in the image (see the notes below).

Build the image once:

```bash
docker build -t looprag .
```

On the Linux host, allow Elasticsearch's mmap check, then run the container with the repository
(including the data extracted from Zenodo) mounted:

```bash
sudo sysctl -w vm.max_map_count=262144     # one-time, on the host

docker run --rm -it \
  -v "$PWD":/workspace/LOOPRAG \
  -w /workspace/LOOPRAG \
  -p 9200:9200 \
  --ulimit nofile=65535:65535 \
  looprag bash
```

Notes:

- Give the container at least 8 GB of RAM (Docker Desktop: Settings -> Resources -> Memory),
  matching the 4 GB Elasticsearch heap plus the indexing workload.
- Set the LLM API keys (Section 5.1) inside the container, or pass them with
  `docker run -e LOOPRAG_OPENAI_API_KEY=... -e LOOPRAG_DEEPSEEK_API_KEY=...`.
- The image is based on Ubuntu 22.04 (Python 3.10), while the paper's original machine ran
  Ubuntu 20.04.4; timings are machine-dependent anyway (see REPRODUCTION.md).
- Intel `icx` is a multi-GB SDK and is not installed. The Zenodo data package already includes
  the paper's `icx` timings, so the tables and figures can be reproduced without it. To re-measure
  with `icx`, install the Intel oneAPI base toolkit inside the container and add `icx` to
  `deal_data/settings.py` (`COMPILER_OPTIONS`).

## 4. Data

The repository intentionally does **not** track data files in Git. The dataset package is released
separately on Zenodo: **10.5281/zenodo.21932848**.

Package the data with:

```bash
./scripts/package_zenodo.sh dist                 # creates the Zenodo archives + SHA256SUMS
```

The script produces three archives (`looprag_benchmarks_*`, `looprag_corpora_*`,
`looprag_results_*`) and optionally includes the complete raw paper runs
(`experiment_results_all_2507.zip`) for the feedback analysis. Download them from Zenodo and
extract all archives inside the repository root so that the following paths exist:

```text
data/raw_data/benchmark/polybench/          # PolyBench 4.2 source tree (30 kernels + utilities/)
data/raw_data/benchmark/tsvc/               # TSVC source kernels (84 kernels + common.c/dummy.c)
data/raw_data/benchmark/LORE_artificial/    # LORE source kernels (49 kernels + lore.c/lore.h)
data/raw_data/rag_polybench_30.json         # PolyBench query set
data/raw_data/rag_polybench_30_ori.json     # PolyBench query set with original checksums/times
data/raw_data/rag_tsvc_84.json              # TSVC query set
data/raw_data/rag_tsvc_84_ori.json          # TSVC query set with original checksums/times
data/raw_data/rag_lore_49.json              # LORE query set
data/raw_data/rag_lore_49_ori.json          # LORE query set with original checksums/times
data/raw_data/looprag_135364.json           # LOOPRAG retrieval corpus (135,364 examples)
data/raw_data/colagen_135364.json           # COLA-Gen retrieval corpus (ablation)
data/elemwise/                              # Element-wise checking inputs (init code lists)
data/rag_result/                            # Precomputed retrieval results (for --rerag)
experiment_results/polybench/               # PolyBench experiment data: original/PLuTo timings,
                                            #   collected tables, re-measured opt timings, f2 list,
                                            #   logs/, pluto_code/, reference_results/
experiment_results/tsvc/                    # TSVC experiment data (same layout)
experiment_results/lore/                    # LORE experiment data (same layout)
```

The benchmark sources come from third-party projects and keep their own licenses:

- **PolyBench/C 4.2**: <http://polybench.sourceforge.net> (L.-N. Pouchet and T. Yuki).
- **TSVC**: <https://github.com/UoB-HPC/TSVC_2> (University of Bristol HPC Group, updated C
  version of the TSVC suite; originally D. Callahan, J. Dongarra, and A. Levine,
  *Supercomputing '88*).
- **LORE**: the authors' project website <https://vectorization.computer> (Z. Chen et al.,
  "LORE: A loop repository for the evaluation of compilers," IISWC 2017; the site may not always
  be reachable, an archival copy is available via the Wayback Machine).

The licensing of the package and its third-party components (PolyBench/TSVC/LORE and
PLuTo-derived outputs) is documented in [LICENSES.md](LICENSES.md), which is included in the
Zenodo upload.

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

Start Elasticsearch first (single-node mode):

```bash
./scripts/start_elasticsearch.sh            # Docker image: bundled 7.13.2 in /opt/elasticsearch
# native install: set ES_HOME (or start manually, e.g.
# cd /path/to/elasticsearch && ./bin/elasticsearch -Ediscovery.type=single-node)
```

The script uses 4 GB heap by default (`-Xms4g -Xmx4g`); pass a size argument to change it
(e.g. `./scripts/start_elasticsearch.sh 6g`). Wait until the log shows "started" before building
the index (see REPRODUCTION.md).

## 6. Corpus Synthesis (plcg submodule)

The retrieval corpus `data/raw_data/looprag_135364.json` (135,364 examples) was synthesized by
the **PLCG** pipeline, integrated as a git submodule at `plcg/`:

1. **Parameter-driven synthesis** (`random_generation.py`) generates parameter models (loop
   depth, statement count, schedule, bounds, arrays, dependencies) and renders them as
   PolyBench-style C programs with annotated SCoPs.
2. **A modified PLuTo** (`plcg/Compilers/pluto_DA`, upstream pluto 0.11.4 plus the
   `--custom-context` global-parameter handling in `plcg/patches/pluto_DA.patch`) optimizes each
   program and records the dataflow report.
3. **Classification and corpus preparation** (`loop_transformation_classifier/`) detect which
   loop transformations (tiling, interchange, skewing, fusion, distribution, shifting) were
   applied and select examples that trigger valuable transformations, producing the corpus JSON
   with `{filename, code, opt_code, info}` fields.

The corpus is used by the Elasticsearch index via the loop-feature vector in `info`
(`settings/mappings/mapping8.json`, `deal_data/weighted_methods.java`).

To reproduce the corpus (build pluto_DA, run the synthesis pipeline), see
[REPRODUCTION.md](REPRODUCTION.md) (Section 8).

## 7. Notes

- Timing is machine-sensitive. Use the same machine and pin CPU frequency if you compare numbers
  against the paper (details in REPRODUCTION.md).
- LLM outputs are not fully deterministic even at `temperature=0`; expect run-to-run variance
  (the paper discusses this in Section 8 and Appendix G).
- All scripts use paths relative to the repository root and are intended to run on Linux.
- The code is released for research purposes. The paper itself is CC-BY 4.0.
