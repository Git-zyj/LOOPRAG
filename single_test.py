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
from collections import defaultdict

# random.seed(1)

class LOOPRAGBenchmarkProcessorRandomRAG(LOOPRAGBenchmarkProcessor):
    """处理基准测试的随机RAG版本，从文件中随机选择示例进行多次实验"""
    
    def __init__(self, args, target_benchmark_id=0, num_experiments=100):
        # 调用父类的初始化方法
        super().__init__(args)
        
        # 设置目标benchmark_id和重复实验次数
        self.target_benchmark_id = target_benchmark_id
        self.num_experiments = num_experiments
        
    def _generate_suffix(self) -> str:
        """生成文件后缀标识"""
        suffix = f"{int(self.args.use_rag)}"
        
        rerank_suffix_map = {
            "serial": "0",
            "hybrid": "1",
            "polycoder_random": "2",
            "manual": "3",
        }
        suffix += rerank_suffix_map.get(self.args.reranking, "3")
        
        score_suffix_map = {
            "bm25": "0",
            "LAScore": "1",
            "weight": "2",
        }
        suffix += score_suffix_map.get(self.args.scoring, "3")
        
        llm_suffix_map = {
            "gpt-4o": "0",
            "deepseek-r1": "1",
            "deepseek-v3": "2",
        }
        suffix += llm_suffix_map.get(self.args.llm, "3")
        
        index_suffix_map = {
            "polycoder": "0",
            "colagen": "1",
        }
        suffix += index_suffix_map.get(self.args.index_name, "2")
        
        return suffix
    
    def process_single_benchmark_multiple_times(self):
        """针对单个benchmark进行多次重复实验"""
        
        with open(self.info_path, "r") as f:
            searchcodes = json.load(f)
            start_id, end_id = self._get_benchmark_range()
            
            # 找到目标benchmark
            target_info = None
            for benchmark_id, info in enumerate(searchcodes[start_id:end_id], start=start_id):
                if benchmark_id == self.target_benchmark_id:
                    target_info = info
                    break
            
            if target_info is None:
                raise ValueError(f"Benchmark ID {self.target_benchmark_id} not found")
            
            # 进行多次重复实验
            for exp_num in range(self.num_experiments):
                self.logger.info(f"Starting experiment {exp_num + 1}/{self.num_experiments} for benchmark {self.target_benchmark_id}")
                self._process_single_benchmark_with_random_rag(self.target_benchmark_id, target_info, exp_num)
    
    def _process_single_benchmark_with_random_rag(self, benchmark_id: int, target_info: Dict, exp_num: int):
        """使用随机RAG示例处理单个基准测试"""
        # 获取benchmark原始sum，时间，code数据
        search_code, basename, ori_sum = target_info["code"], target_info["filename"], target_info['ori_sum']
        
        # 初始化结果 - 为每个实验创建新的结果对象
        self.results_all = self._initialize_results(benchmark_id, basename)
        self.results_all.exec_time_all[f"original"] = [float(t) for t in self.ori_times[basename]]
        self.results_all.opt_codes[f"original"] = search_code
        
        self.logger.info(f"{benchmark_id}th in {self.args.benchmark} (exp {exp_num}): {basename}")
        
        # 使用随机RAG示例
        self._select_rag_examples()
        
        # 生成优化代码
        opt_responses, messages_all = self._generate_first_optimizations(search_code)
        self.logger.info(f"{basename} (exp {exp_num}) initial generation finished")
        
        # 处理第一次编译反馈
        self._process_first_compile_feedback(opt_responses, messages_all, ori_sum)
        self.logger.info(f"{basename} (exp {exp_num}) feedback compile 1 finished")
        
        if not self.args.ranking == "manual":
            # 处理时间反馈
            fi_response, fi_messages = self._process_time_feedback(search_code)
            self.logger.info(f"{basename} (exp {exp_num}) feedback time finished")
            
            # 处理第二次（final）编译反馈
            self._process_final_compile_feedback(fi_response, fi_messages, ori_sum)
            self.logger.info(f"{basename} (exp {exp_num}) feedback compile 2 finished")
        
        # 记录结果 - 保持原有文件路径和格式
        self._record_single_result()
    
    def _select_rag_examples(self):
        """从polycoder文件中随机选择RAG示例"""
        # 随机选择3个示例
        
        self.results_retrieval = defaultdict(list)
        # 选择1：为所有方法分配相同的随机示例
        if self.args.ranking == "polycoder_random":
            # 加载polycoder示例数据
            polycoder_examples_path = "./data/raw_data/polycoder_135364.json"
            with open(polycoder_examples_path, 'r') as f:
                polycoder_examples = json.load(f)
            
            for idx in range(2 * self.args.method_num):
                # 获取3个随机索引
                random_indices = random.sample(range(len(polycoder_examples)), 3)

                # 通过索引获取对应的元素
                self.results_all.demo_id[str(idx)] = []
                for i in random_indices:
                    self.results_all.demo_id[str(idx)].append(polycoder_examples[i]['filename'])
                    self.results_retrieval[str(idx)].append({"_score": 200, "_id": polycoder_examples[i]['filename'], "_source": {"code": polycoder_examples[i]['code'], "opt_code": polycoder_examples[i]['opt_code']}})
        elif self.args.ranking == "manual":
            
            manual_examples_path = "./tmp/demonstration_manual.json"
            with open(manual_examples_path, 'r') as f:
                manual_examples = json.load(f)

            idx = 0 # 固定idx为0
            self.results_all.demo_id[str(idx)] = []

            for i in range(len(manual_examples)):
            # 获取3个示例的对应的元素
                self.results_all.demo_id[str(idx)].append(manual_examples[i]['filename'])
                self.results_retrieval[str(idx)].append({"_score": 200, "_id": manual_examples[i]['filename'], "_source": {"code": manual_examples[i]['code'], "opt_code": manual_examples[i]['opt_code']}})
        else:
            raise ValueError(f"Unsupported reranking method: {self.args.reranking}")
    
    def _generate_first_optimizations(self, search_code: str) -> Tuple[Dict[str, str], Dict[str, str]]:
        """生成第一轮优化代码 - 修改为使用随机示例"""
        opt_responses = {}
        messages_all = {}
        
        for idx in self.results_all.demo_id:
            # 使用随机选择的示例
            examples = self.results_retrieval[str(idx)]
            
            opt_response, messages = get_first_optcode_from_llm(
                self.args.llm, 
                self.args.use_rag, 
                search_code, 
                examples, 
                self.threshold, 
                self.args.bound, 
            )
            
            opt_responses[idx] = opt_response
            messages_all[idx] = messages
            
        return opt_responses, messages_all

def main(args):
    """主入口函数"""
    # 针对benchmark_id=0进行100次实验
    processor = LOOPRAGBenchmarkProcessorRandomRAG(args, target_benchmark_id=28, num_experiments=100)
    processor.process_single_benchmark_multiple_times()

if __name__ == "__main__":
    # 使用示例
    class Args:
        def __init__(self):
            self.benchmark = "polybench"
            self.use_rag = True
            self.reranking = "polycoder_random"
            self.scoring = "LAScore"
            self.llm = "deepseek-v3"
            self.index_name = "polycoder"
            self.rerag = False
            self.es_host = ""
            self.method_num = 3
            self.bound = None
    
    # 创建Args实例
    args_instance = Args()
    main(args_instance)
    # pass