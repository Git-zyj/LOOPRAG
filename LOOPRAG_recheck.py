# -*- coding: utf-8 -*-
"""
LOOPRAG resume utility: recheck compilation, equivalence checking and timing
for the candidates recorded in an existing result file.
Invoked via `python LOOPRAG.py --redo recheck`.

Result-file handling:
  * A redo run does not register a new suffix entry on start, so the "latest"
    entry still points to the most recent complete result file.
  * The selected benchmark entries are updated in memory, then the complete
    result list is written back atomically and only then is the current
    timestamp registered as the latest entry.
  * Same-hour runs update the source file in place; runs in a later hour write
    a new timestamped file that collect_results picks up via
    suffix_to_result_lists.json[-1]. No duplicate lines are ever appended.
"""

import json
import os
import random
from typing import Dict, List

from LOOPRAG import LOOPRAGBenchmarkProcessor, BenchmarkResult

random.seed(1)


class RedoResultWriterMixin:
    """Shared result-file handling for the --redo utilities."""

    def _setup_log_and_result_paths(self):
        # Same paths as the base class, but do not register a new suffix entry:
        # the entry is only added after a successful, complete write.
        log_record_path = f"{self.results_dir}/log_{self.suffix}_{self.today}.jsonl"
        result_record_path = f"{self.results_dir}/result_{self.suffix}_{self.today}.jsonl"
        return log_record_path, result_record_path

    def _load_existing_results(self) -> List[Dict]:
        """Return the entries of the latest complete result file for the suffix."""
        name_lists_path = f"./experiment_results/{self.args.benchmark}/logs/suffix_to_result_lists.json"
        with open(name_lists_path, "r") as f:
            er_paths = json.load(f)

        entries = er_paths.get(self.suffix, [])
        if not entries:
            raise FileNotFoundError(
                f"No existing result entries for suffix {self.suffix}; "
                "run the main pipeline first."
            )
        source_ts = entries[-1]
        source_path = (
            f"./experiment_results/{self.args.benchmark}/logs/{source_ts}/"
            f"result_{self.suffix}_{source_ts}.jsonl"
        )
        if not os.path.isfile(source_path):
            raise FileNotFoundError(f"Latest result file is missing: {source_path}")
        print(f"read results from {source_path}")
        with open(source_path, "r") as f:
            return [json.loads(line) for line in f]

    def _write_results(self, results_all: List[Dict]):
        """Write the complete result list atomically, then register it as the
        latest entry so collect_results keeps reading exactly one file."""
        os.makedirs(self.results_dir, exist_ok=True)
        tmp_path = self.result_record_path + ".tmp"
        with open(tmp_path, "w") as f:
            for entry in results_all:
                json.dump(entry, f)
                f.write("\n")
        os.replace(tmp_path, self.result_record_path)

        name_lists_path = f"./experiment_results/{self.args.benchmark}/logs/suffix_to_result_lists.json"
        with open(name_lists_path, "r") as f:
            names = json.load(f)
        entries = names.setdefault(self.suffix, [])
        if self.today not in entries:
            entries.append(self.today)
        with open(name_lists_path, "w") as f:
            json.dump(names, f)


class LOOPRAGBenchmarkProcessorRecheck(RedoResultWriterMixin, LOOPRAGBenchmarkProcessor):
    """Reuse an existing result file and rerun equivalence checking."""

    def __init__(self, args):
        super().__init__(args)

    def process_all_benchmarks(self):
        results_all = self._load_existing_results()
        results_map = {r["benchmark_id"]: i for i, r in enumerate(results_all)}

        with open(self.info_path, "r") as f:
            searchcodes = json.load(f)

        if self.args.exec_id_list:
            id_list = self.args.exec_id_list
            benchmarks = [searchcodes[i] for i in id_list]
        else:
            id_list, benchmarks = range(len(searchcodes)), searchcodes

        for benchmark_id, target_info in zip(id_list, benchmarks):
            line_idx = results_map.get(benchmark_id)
            if line_idx is None:
                print(
                    f"benchmark {benchmark_id} not found in the source result file; "
                    "appending a new entry"
                )
                self.results_all = self._initialize_results(
                    benchmark_id, target_info["filename"]
                )
                results_all.append(None)
                line_idx = len(results_all) - 1
                results_map[benchmark_id] = line_idx
            else:
                self.results_all = BenchmarkResult.from_dict(results_all[line_idx])

            self._process_single_benchmark(benchmark_id, target_info)
            results_all[line_idx] = self.results_all.to_dict()

        self._write_results(results_all)

        if self.args.use_rag and not self.args.rerag:
            self._save_retrieval_results()

    def _process_single_benchmark(self, benchmark_id: int, target_info: Dict):
        search_code, basename, ori_sum = (
            target_info["code"],
            target_info["filename"],
            target_info["ori_sum"],
        )

        self.logger.info(f"{benchmark_id}th in {self.args.benchmark}: {basename}")

        # rerun equivalence checking for candidates that compiled
        for idx in self.results_all.pass_compile_1st:
            if self.results_all.pass_compile_1st[idx] or self.results_all.pass_compile_2nd[idx]:
                self._equivalence_checking(idx, ori_sum)

        # time feedback -> final generation
        fi_response, fi_messages = self._process_time_feedback(search_code)
        self.logger.info(f"{basename} feedback time finished")

        # final compile feedback
        self._process_final_compile_feedback(fi_response, fi_messages, ori_sum)
        self.logger.info(f"{basename} feedback compile 2 finished")


def main(args):
    processor = LOOPRAGBenchmarkProcessorRecheck(args)
    processor.process_all_benchmarks()
