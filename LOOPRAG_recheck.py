# -*- coding: utf-8 -*-
"""
LOOPRAG resume utility: recheck compilation, equivalence checking and timing
for the candidates recorded in an existing result file.
Invoked via `python LOOPRAG.py --redo recheck`.
"""

import json
import os
import random
from typing import Dict

from LOOPRAG import LOOPRAGBenchmarkProcessor, BenchmarkResult

random.seed(1)


class LOOPRAGBenchmarkProcessorRecheck(LOOPRAGBenchmarkProcessor):
    """Reuse an existing result file and rerun equivalence checking."""

    def __init__(self, args):
        super().__init__(args)

    def process_all_benchmarks(self):
        with open(f"experiment_logs/{self.args.benchmark}/suffix_to_result_lists.json", "r") as f:
            er_paths = json.load(f)

        results_path = f"./experiment_logs/{self.args.benchmark}/{er_paths[self.suffix][-1]}/result_{self.suffix}_{er_paths[self.suffix][-1]}.jsonl"
        print(f"read results from {results_path}")
        with open(results_path, "r") as f:
            results_all = [json.loads(line) for line in f]

        with open(self.info_path, "r") as f:
            searchcodes = json.load(f)

        if self.args.exec_id_list:
            id_list = self.args.exec_id_list
            benchmarks = [searchcodes[i] for i in id_list]
        else:
            id_list, benchmarks = range(len(searchcodes)), searchcodes

        for benchmark_id, target_info in zip(id_list, benchmarks):
            self.results_all = BenchmarkResult.from_dict(results_all[benchmark_id])
            self._process_single_benchmark(benchmark_id, target_info)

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

        self._record_results()

    def _record_results(self):
        """Append the (updated) result for one benchmark."""
        with open(self.result_record_path, "a") as f:
            json.dump(self.results_all.to_dict(), f)
            f.write("\n")


def main(args):
    processor = LOOPRAGBenchmarkProcessorRecheck(args)
    processor.process_all_benchmarks()
