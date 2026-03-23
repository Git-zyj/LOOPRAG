# -*- coding: utf-8 -*-

"""

restart after compile and from equivalence checking, got line 238

"""

import re
import os
import datetime
import time
import numpy as np
from deal_data import *
import json
import log
import random
from typing import Dict, List, Tuple, Optional, Union, Any
from LOOPRAG import LOOPRAGBenchmarkProcessor

random.seed(1)

class LOOPRAGBenchmarkProcessorRecheck(LOOPRAGBenchmarkProcessor):
    """处理基准测试的Recheck版本，复用LOOPRAG的功能并修改process_all_benchmarks方法"""
    
    def __init__(self, args):
        # 调用父类的初始化方法
        super().__init__(args)
        
    def process_all_benchmarks(self):
        """处理所有基准测试 - Recheck版本"""
        
        with open(f"experiment_results_all/{self.args.benchmark}/suffix_to_result_lists.json", 'r') as f:
            er_paths = json.load(f)
        
        results_all = []
        results_path = f"./experiment_results_all/polybench/{er_paths[self.suffix][-1]}/result_{self.suffix}_{er_paths[self.suffix][-1]}.jsonl"
        print(f"read results from {results_path}")
        with open(results_path, "r") as f:
            for line in f:
                results_all.append(json.loads(line))
        
        with open(self.info_path, "r") as f:
            searchcodes = json.load(f)
            start_id, end_id = self._get_benchmark_range()
            
            for benchmark_id, target_info in enumerate(searchcodes[start_id:end_id], start=start_id):
                
                # self._deepseek_official_discount_time() # I'm poor XD
                self.results_all = BenchmarkResult.from_dict(results_all[benchmark_id])
                self._process_single_benchmark(benchmark_id, target_info)
            
            # 保存retrieval结果
            if self.args.use_rag and not self.args.rerag:
                self._save_retrieval_results()

    def _process_single_benchmark(self, benchmark_id: int, target_info: Dict):
        """处理单个基准测试 - Recheck版本"""
        # 获取benchmark原始sum，时间，code数据
        search_code, basename, ori_sum = target_info["code"], target_info["filename"], target_info['ori_sum']
        
        self.logger.info(f"{benchmark_id}th in {self.args.benchmark}: {basename}")
        
        # 重新进行等价性检查
        for idx in self.results_all.pass_compile_1st:
            if self.results_all.pass_compile_1st[idx] or self.results_all.pass_compile_2nd[idx]:
                self._equivalence_checking(idx, ori_sum)
        
        # 处理时间反馈
        fi_response, fi_messages = self._process_time_feedback(search_code)
        self.logger.info(f"{basename} feedback time finished")
        
        # 处理第二次（final）编译反馈
        self._process_final_compile_feedback(fi_response, fi_messages, ori_sum)
        self.logger.info(f"{basename} feedback compile 2 finished")
        
        # 记录结果
        self._record_results()

    def _equivalence_checking(self, idx: str, ori_sum: str):
        """处理编译成功的情况，进行check sum和element，并修改results_all"""
        basename = self.results_all.benchmark_basename
        print(f"equivalence checking for {basename}_{idx}")
        
        # 执行并检查结果
        exec_path = os.path.join(self.opt_dir, f"{basename}_{idx}.{self.suffix}.out")
        (
            self.results_all.pass_exec[idx],
            self.results_all.pass_checksum[idx],
            self.results_all.exec_time_all[idx]
        ) = benchmark_checksum(self.args.benchmark, exec_path, ori_sum)
        
        if self.results_all.pass_checksum[idx] == True:
            # 元素级检查
            opt_file_path = os.path.join(self.opt_dir, f"{basename}_{idx}.{self.suffix}.c")
            self.results_all.pass_checkelem[idx] = benchmark_elemwise(self.args.benchmark, opt_file_path)
        
            if self.results_all.pass_checkelem[idx] == False:
                self.results_all.exec_time_all[idx] = [np.inf]
        else:
            self.results_all.pass_checkelem[idx] = False

    def _prepare_time_feedback(self) -> List:
        """准备时间反馈数据 - Recheck版本"""
        time_for_feedback = []
        for idx, time_all in self.results_all.exec_time_all.items():
            # Convert list to numpy array for easier operations
            time_all = np.array(time_all, dtype=np.float64)
            
            # Replace 0 with inf
            time_all[time_all == 0] = np.inf
            
            # Check for mixed infinity and finite values
            has_inf = np.isinf(time_all).any()
            all_inf = np.isinf(time_all).all()
            
            if has_inf and not all_inf:
                print(f"Mixed infinite and finite values found in {time_all} from {self.results_all.benchmark_basename}_{idx}")
                time_all = np.ma.masked_invalid(time_all)  # 屏蔽无效值（inf和nan）
            
            # Calculate mean (will be inf if all values are inf)
            time_mean = np.mean(time_all)
            
            time_for_feedback.append((time_mean, idx, self.results_all.opt_codes[idx]))
                
        time_for_feedback.sort() # exec time rank
        
        return time_for_feedback

    def _record_results(self):
        """记录结果 - Recheck版本"""
        with open(self.result_record_path, "a") as f:
            json.dump(self.results_all.to_dict(), f)
            f.write("\n")

def main(args):
    """主入口函数"""
    processor = LOOPRAGBenchmarkProcessorRecheck(args)
    processor.process_all_benchmarks()

if __name__ == "__main__":
    # class Args:
    #     benchmark = "polybench"
    #     use_rag = True
    #     reranking = "serial"
    #     scoring = "weight"
    #     llm = "deepseek-v3"
    #     index_name = "polycoder"
    #     rerag = True
    #     es_host = ""
    #     method_num = 3
    
    # main(Args())
    pass