# -*- coding: utf-8 -*-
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

class LOOPRAGBenchmarkProcessorRefinal(LOOPRAGBenchmarkProcessor):
    """处理基准测试的Refinal版本，复用LOOPRAG的功能并修改process_all_benchmarks方法"""
    
    def __init__(self, args):
        # 调用父类的初始化方法
        super().__init__(args)
        
    def process_all_benchmarks(self):
        """处理所有基准测试 - Refinal版本"""
        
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
        """处理单个基准测试 - Refinal版本"""
        # 获取benchmark原始sum，时间，code数据
        search_code, basename, ori_sum = target_info["code"], target_info["filename"], target_info['ori_sum']
        
        self.logger.info(f"{benchmark_id}th in {self.args.benchmark}: {basename}")
        
        # 处理时间反馈
        fi_response, fi_messages = self._process_time_feedback(search_code)
        self.logger.info(f"{basename} feedback time finished")
        
        # 处理第二次（final）编译反馈
        self._process_final_compile_feedback(fi_response, fi_messages, ori_sum)
        self.logger.info(f"{basename} feedback compile 2 finished")
        
        # 记录结果
        self._record_results()

def main(args):
    """主入口函数"""
    processor = LOOPRAGBenchmarkProcessorRefinal(args)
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