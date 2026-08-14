# -*- coding: utf-8 -*-

import argparse
import os
import datetime
import time
import numpy as np
import json
import log
import random

from math import comb
from typing import Dict, List, Tuple, Optional, Union, Any
from itertools import combinations

from deal_data import BenchmarkResult, benchmark_checksum, benchmark_compile, benchmark_elemwise, retrieval_process, llm_rerank, get_first_optcode_from_llm, get_newoptcode_from_llm, get_final_code_from_llm, extract_and_concatenate, code_recombine

random.seed(1)

class LOOPRAGBenchmarkProcessor:
    """处理基准测试的主类，封装所有处理逻辑和状态"""
    
    def __init__(self, args):
        self.args = args
        # YYMMDDHH: include the year so runs from different years never collide.
        self.today = datetime.datetime.now().strftime('%y%m%d%H')
        
        # 初始化路径
        self._setup_paths()
        os.makedirs(self.opt_dir, exist_ok=True)
        
        # 结果目录
        self.results_dir = f"./experiment_results/{self.args.benchmark}/logs/{self.today}"
        os.makedirs(self.results_dir, exist_ok=True)
        
        # 生成文件后缀标识
        self.suffix = self._generate_suffix()
        self.args.suffix = self.suffix
        
        # 获取rag分数threshold
        score_threshold_map = {
            "bm25": 10,
            "LAScore": 180, # LAScore = bm25 + weight
            "weight": 170,
        }
        self.threshold = score_threshold_map.get(self.args.scoring, 10)
        
        # 设置文件路径
        self.rag_examples_path = f"data/rag_result/{self.args.benchmark}/rag_examples_{self.args.index_name}_{self.args.scoring}.json"
        
        self.log_record_path, self.result_record_path = self._setup_log_and_result_paths()
        
        # 初始化日志
        self.logger = log.setup_logging(record_path=self.log_record_path)
        self.logger.info(vars(self.args))
        
        # 加载必要数据
        self.results_retrieval, self.ori_times = self._load_data() # rerag needed
        
    def _setup_paths(self) -> Tuple[str, str, str]:
        """设置基础路径配置(ori, info, opt)"""
        benchmark = self.args.benchmark
        if benchmark == 'polybench':
            self.ori_dir, self.info_path, self.opt_dir = "./data/raw_data/benchmark/polybench", "./data/raw_data/rag_polybench_30_ori.json", "./experiment_results/polybench/opt_files"
        elif benchmark == "tsvc":
            self.ori_dir, self.info_path, self.opt_dir = "./data/raw_data/benchmark/tsvc/cfiles", "./data/raw_data/rag_tsvc_84_ori.json", "./experiment_results/tsvc/opt_files"
        elif benchmark == "lore":
            self.ori_dir, self.info_path, self.opt_dir = "./data/raw_data/benchmark/LORE_artificial", "./data/raw_data/rag_lore_49_ori.json", "./experiment_results/lore/opt_files"
        else:
            raise ValueError("no such dataset")

    def _generate_suffix(self) -> str:
        """生成文件后缀标识"""
        suffix = f"{int(self.args.use_rag)}"
        
        rerank_suffix_map = {
            "serial": "0",
            "hybrid": "1",
        }
        suffix += rerank_suffix_map.get(self.args.reranking, "2")
        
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
            "looprag": "0",
            "colagen": "1",
        }
        suffix += index_suffix_map.get(self.args.index_name, "2")
        
        return suffix

    def _setup_log_and_result_paths(self) -> Tuple[str, str]:
        """设置日志和结果记录路径"""
        log_record_path = f"{self.results_dir}/log_{self.suffix}_{self.today}.jsonl"
        
        result_record_path = f"{self.results_dir}/result_{self.suffix}_{self.today}.jsonl"
        
        # store the latest name of llm result
        name_lists_path = f"./experiment_results/{self.args.benchmark}/logs/suffix_to_result_lists.json"
        if os.path.exists(name_lists_path) and os.stat(name_lists_path).st_size > 0:
            with open(name_lists_path, "r") as f:
                names = json.load(f)
                if self.suffix in names:
                    if not self.today in names[self.suffix]:
                        names[self.suffix].append(self.today)
                else:
                    names[self.suffix] = [self.today]
        else:
            names = {}
        
        with open(name_lists_path, "w") as f:
            json.dump(names, f)
        
        return log_record_path, result_record_path

    def _load_data(self) -> Tuple[Dict, Dict]:
        """加载retrieval(args.rerag)和原始时间数据"""
        with open(f"./experiment_results/{self.args.benchmark}/{self.args.benchmark}_ori_time.gcc-15.json", "r") as ft:
            if self.args.rerag:
                self.logger.info(f"obtain retrieval results from {self.rag_examples_path}")
                with open(self.rag_examples_path, 'r') as fr:
                    return json.load(fr), json.load(ft)
            return {}, json.load(ft)

    def _initialize_results(self, benchmark_id: int, name: str) -> BenchmarkResult:
        """初始化单个benchmark的实验结果记录"""
        return BenchmarkResult(
            benchmark_id=benchmark_id,
            benchmark_basename=name,
            demo_id={},
            pass_compile_1st={},
            pass_compile_2nd={},
            pass_exec={},
            pass_checksum={},
            pass_checkelem={},
            exec_time_all={},
            opt_codes={}
        )

    def _get_benchmark_range(self) -> Tuple[int, int]:
        """Get the benchmark id range for a dataset (used by redo utilities)."""
        ranges = {
            "polybench": (0, 30),
            "tsvc": (0, 84),
            "lore": (0, 49),
        }
        return ranges.get(self.args.benchmark, (0, -1))

    def _deepseek_official_discount_time(self):
        if "deepseek" in self.args.llm:
            while True:
                # 获取当前时间
                now = datetime.datetime.now()
                
                # 获取当前小时和分钟
                current_hour = now.hour
                current_minute = now.minute

                # 检查是否在 0:30 到 8:30 之间
                if (current_hour == 0 and current_minute >= 30) or (0 < current_hour < 8) or (current_hour == 8 and current_minute < 30):
                    print("当前时间在 0:30 到 8:30 之间，继续执行。")
                    break
                elif (current_hour == 0):
                    print(f"当前时间为{now}，在 0:00 到 0:30 之间，注意即将开始循环。")
                    # 暂定一段时间再检查，防止过于频繁
                    time.sleep(300)  # 暂定 5 min
                else:
                    print(f"当前时间为{now}，不在 0:30 到 8:30 之间，暂定循环。")
                    # 暂定一段时间再检查，防止过于频繁
                    time.sleep(1800)  # 暂定 30 min

    def process_all_benchmarks(self):
        """处理所有基准测试"""
        
        with open(self.info_path, "r") as f:
            searchcodes = json.load(f)
            
            if self.args.exec_id_list:
                id_list = self.args.exec_id_list
                benchmarks = [searchcodes[id] for id in self.args.exec_id_list]
            else:
                id_list, benchmarks = range(len(searchcodes)), searchcodes
            
            for benchmark_id, target_info in zip(id_list, benchmarks):
                
                # self._deepseek_official_discount_time() # I'm poor XD
                self._process_single_benchmark(benchmark_id, target_info)
            
            # 保存retrieval结果
            if self.args.use_rag and not self.args.rerag:
                self._save_retrieval_results()

    def _process_single_benchmark(self, benchmark_id: int, target_info: Dict):
        """处理单个基准测试"""
        # 获取benchmark原始sum，时间，code数据
        search_code, basename, ori_sum = target_info["code"], target_info["filename"], target_info['ori_sum']
        
        # 初始化结果
        self.results_all = self._initialize_results(benchmark_id, basename)
        self.results_all.exec_time_all[f"original"] = [float(t) for t in self.ori_times[basename]]
        self.results_all.opt_codes[f"original"] = search_code
        
        self.logger.info(f"{benchmark_id}th in {self.args.benchmark}: {basename}")
        
        # retrieval处理
        if self.args.use_rag:
            self._handle_rag_process(basename, target_info)
            
            # for hit in self.results_retrieval[basename]:
            #     print(f"Code: {hit['_source']['code']}")
            #     print(f"Optimized Code: {hit['_source']['opt_code']}")
            
            self._select_rag_examples(search_code, basename)
        else:
            # 无 RAG 时与 RAG 分支保持一致：method_num - 1 个首轮候选 + final = K
            for idx in range(self.args.method_num - 1):
                self.results_all.demo_id[str(idx)] = []
            
        # 生成优化代码
        opt_responses, messages_all = self._generate_first_optimizations(search_code)
        self.logger.info(f"{basename} initial generation finished")
        
        # 处理第一次编译反馈
        self._process_first_compile_feedback(opt_responses, messages_all, ori_sum)
        self.logger.info(f"{basename} feedback compile 1 finished")
        
        # 处理时间反馈
        fi_response, fi_messages = self._process_time_feedback(search_code)
        self.logger.info(f"{basename} feedback time finished")
        
        # 处理第二次（final）编译反馈
        self._process_final_compile_feedback(fi_response, fi_messages, ori_sum)
        self.logger.info(f"{basename} feedback compile 2 finished")
        
        # 记录结果
        self._record_single_result()

    def _handle_rag_process(self, basename: str, target_info: Dict) -> List:
        """处理retrieval流程"""
        if not self.args.rerag:
            results_hits = retrieval_process(
                target_info, 
                self.args.es_host, 
                self.args.index_name, 
                self.args.search_size, 
                self.args.scoring
            )
            self.results_retrieval[basename] = results_hits

    def _select_rag_examples(self, search_code: str, basename: str):
        """RAG示例选择方式: hybrid(rerank + random), serial"""
        
        # TODO for reranking mechanism
        # 3: llm rerank
        # 2: hybrid (llm rerank + random) - half + half 
        # 1: no rerank, serial - C(search_size, example_num)
        # 0: random
        
        # TODO only support example_num = 3 now
        select_list_all = sorted(list(combinations(range(self.args.search_size), self.args.example_num)), key=lambda c: (sum(c), tuple(-x for x in c))) # C(10, 3) in default
        
        # TODO 传递id而不是example!!!!!!
        if self.args.reranking == "hybrid":
            # 混合选择：LLM重排和随机选择
            half_method_num = self.args.method_num // 2
            # LLM重排选择
            reranked_id_list = llm_rerank(search_code, self.results_retrieval[basename])
            select_id_lists = select_list_all[:half_method_num]
            for idx in range(half_method_num):
                demo_id_list = [reranked_id_list[j] for j in select_id_lists[idx]]
                self.results_all.demo_id[str(idx)] = demo_id_list
            
            # 随机选择
            for idx in range(half_method_num, self.args.method_num - 1):
                select_id_list = random.sample(range(self.args.search_size), self.args.example_num)
                demo_id_list = [j for j in select_id_list]
                self.results_all.demo_id[str(idx)] = demo_id_list
                
        elif self.args.reranking == "serial":
            # 顺序选择
            select_id_lists = select_list_all[:self.args.method_num - 1] # 7 - 1 = 6 in default
            for idx in range(self.args.method_num - 1):
                demo_id_list = [j for j in select_id_lists[idx]]
                self.results_all.demo_id[str(idx)] = demo_id_list
        else:
            raise ValueError(f"no such option for rerank:{self.args.reranking}")

    def _generate_first_optimizations(self, search_code: str) -> Tuple[Dict[str, str], Dict[str, str]]:
        """生成第一轮优化代码"""
        opt_responses = {}
        messages_all = {}
        
        for idx in self.results_all.demo_id:
            # print(self.results_all.demo_id[idx])
            examples = [self.results_retrieval[self.results_all.benchmark_basename][example_id] for example_id in self.results_all.demo_id[idx]]
            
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

    def _process_first_compile_feedback(self, opt_responses: List, messages_all: List, ori_sum: str, ):
        """处理编译反馈"""
        
        for idx in opt_responses: # the same in messages_all
            self._process_single_compile_feedback(
                opt_responses[idx], messages_all[idx], idx, ori_sum
            )

    def _process_single_compile_feedback(self, opt_response: str, messages: List, idx: str, ori_sum: str, ):
        """处理单个编译反馈"""
        compile_error_1st = self._compile_and_testing(
            opt_response,  
            idx, 
            ori_sum, 
        )
        
        if compile_error_1st is None: # None
            self.results_all.pass_compile_1st[idx] = True
        else: # std.err from sp.run
            self.results_all.pass_compile_1st[idx] = False
            
            # 记录错误日志
            with open(f"{self.results_dir}/compile_error_{self.today}.txt", "a") as f:
                f.write(f"{self.results_all.benchmark_id} {self.results_all.benchmark_basename} {idx}, compile 1\n{compile_error_1st}\n")
            
            # 获取修正后的代码
            feedback_response = get_newoptcode_from_llm(
                self.args.llm, 
                messages, 
                compile_error_1st, 
                opt_response,
                self.args.bound, 
            )
                
            compile_error_2nd = self._compile_and_testing(
                feedback_response, 
                idx, 
                ori_sum, 
            )
            
            if compile_error_2nd is None:
                self.results_all.pass_compile_2nd[idx] = True
            else:
                self.results_all.pass_compile_2nd[idx] = False
                self.results_all.pass_exec[idx] = False
                self.results_all.pass_checksum[idx] = False
                self.results_all.pass_checkelem[idx] = False
                self.results_all.exec_time_all[idx] = [np.inf]
                
                with open(f"{self.results_dir}/compile_error_{self.today}.txt", "a") as f:
                    f.write(f"{self.results_all.benchmark_id} {self.results_all.benchmark_basename} {idx}, compile 2\n{compile_error_2nd}\n")

    def _compile_and_testing(self, opt_response: str, idx: str, ori_sum: str, ) -> Optional[str|None]:
        """检查等价性"""
        
        opt_code, _ = extract_and_concatenate(opt_response)
        opt_file_path = code_recombine(
            opt_code,
            self.results_all.benchmark_basename,
            idx,
            self.suffix,
            self.ori_dir,
            self.opt_dir,
        )
        output_path = opt_file_path[:-2] + '.out' # .c -> .out
        
        # 编译尝试
        compile_error = benchmark_compile(
            self.args.benchmark, opt_file_path, self.ori_dir, output_path,
            header_path=os.path.join(self.ori_dir, os.path.dirname(self.results_all.benchmark_basename)),
        )
        self.results_all.opt_codes[idx] = opt_code
        
        # 编译成功后testing
        if compile_error is None: # TODO: None means pass, else fail
            self._equivalence_checking(idx, ori_sum)
        
        return compile_error

    def _equivalence_checking(self, idx: str, ori_sum: str):
        """处理编译成功的情况，进行 check sum 和 element 检查，并修改 results_all。

        正确性比对方法由 --check_method 控制：
          - both:      checksum + element-wise（论文默认，全流程复现）
          - checksum:  仅 checksum（更快，适合时间有限的复现）
          - checkelem: 仅 element-wise（不强制 checksum）
        """
        basename = self.results_all.benchmark_basename
        print(f"equivalence checking for {basename}_{idx}")
        exec_path = os.path.join(self.opt_dir, f"{basename}_{idx}.{self.suffix}.out")

        if self.args.check_method == "checkelem":
            # 仅 element-wise：直接测量执行时间，不用 checksum 卡时间
            (
                self.results_all.pass_exec[idx],
                _,
                self.results_all.exec_time_all[idx],
            ) = benchmark_checksum(self.args.benchmark, exec_path, ori_sum=None)
            self.results_all.pass_checksum[idx] = True  # 不强制 checksum
            opt_file_path = os.path.join(self.opt_dir, f"{basename}_{idx}.{self.suffix}.c")
            self.results_all.pass_checkelem[idx] = benchmark_elemwise(self.args.benchmark, opt_file_path)
            if self.results_all.pass_checkelem[idx] == False:
                self.results_all.exec_time_all[idx] = [np.inf]
            return

        (
            self.results_all.pass_exec[idx],
            self.results_all.pass_checksum[idx],
            self.results_all.exec_time_all[idx],
        ) = benchmark_checksum(self.args.benchmark, exec_path, ori_sum)

        if self.results_all.pass_checksum[idx] == True:
            if self.args.check_method == "both":
                # 元素级检查
                opt_file_path = os.path.join(self.opt_dir, f"{basename}_{idx}.{self.suffix}.c")
                self.results_all.pass_checkelem[idx] = benchmark_elemwise(self.args.benchmark, opt_file_path)
                if self.results_all.pass_checkelem[idx] == False:
                    self.results_all.exec_time_all[idx] = [np.inf]
            else:  # checksum only
                self.results_all.pass_checkelem[idx] = True  # 不强制 element-wise
        else:
            self.results_all.pass_checkelem[idx] = False
            
        # print(self.results_all.to_dict(["benchmark_id", "benchmark_basename", "pass_compile_2nd", "pass_exec", "pass_checksum", "pass_checkelem", "exec_time_all"]))

    def _process_time_feedback(self, search_code: str) -> Tuple[str, List]:
        """处理时间反馈"""
        # 准备时间反馈数据
        feedback_list = self._prepare_time_feedback()
        
        # 生成最终优化代码
        return get_final_code_from_llm(self.args.llm, search_code, feedback_list)

    def _prepare_time_feedback(self) -> List:
        """准备时间反馈数据"""
        time_for_feedback = []
        for idx, time_all in self.results_all.exec_time_all.items():
            # print(time_all)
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

    def _process_final_compile_feedback(self, fi_response: str, fi_messages: List, ori_sum: str, ):
        """处理最终编译"""
        self._process_single_compile_feedback(
            fi_response, fi_messages, "final", ori_sum, 
        )

    def _record_single_result(self):
        """记录结果"""
        with open(self.result_record_path, "a") as f:
            json.dump(self.results_all.to_dict(), f)
            f.write("\n")

    def _save_retrieval_results(self):
        """保存retrieval结果"""
        self.logger.info(f"Store retrieval results in {self.rag_examples_path}")
        with open(self.rag_examples_path, 'w') as f:
            json.dump(self.results_retrieval, f)

def main(args):
    """主入口函数"""
    processor = LOOPRAGBenchmarkProcessor(args)
    processor.process_all_benchmarks()

if __name__ == "__main__":
    
    def json_list(arg):
        return json.loads(arg)
    
    argparser = argparse.ArgumentParser()
    argparser.add_argument(
        "-b", 
        "--benchmark",
        type=str,
        default="polybench",
        choices=["polybench", "lore", "tsvc"],
    )
    argparser.add_argument(
        "-l",
        "--exec_id_list",
        type=json_list,
        default='[]',
        help="select certain ids of benchmark for testing",
    )    
    argparser.add_argument(
        "--search_size", type=int, default=10, help="number of retrieval results from top n score. 10 in default"
    )
    argparser.add_argument(
        "--example_num", type=int, default=3, help="TODO: only support fixed 3 now"
    )    
    argparser.add_argument(
        "--method_num", type=int, default=7, help="number of generation results besides the final (TODO: select method_num from C(search_size, example_num) with final 1. Get 6 from C(10, 3) and final 1 as pass 7 in default)"
    )
    argparser.add_argument(
        "--bound",
        type=int,
        default=None,
        help="max length of optimized code or error info sent to llm(TODO: no such limit needed now)",
    )
    argparser.add_argument(
        "--use_rag", 
        action="store_true", 
        help="use rag"
    )
    argparser.add_argument(
        "-s", 
        "--scoring", 
        type=str,
        default="bm25",
        help="scoring methods for retrival (need --use_rag as prerequisite). LAScore:loop-aware, weight:loop-aware w/o bm25, bm25:bm25.", 
        choices=["LAScore", "weight", "bm25"],
    )
    argparser.add_argument(
        "--reranking", 
        type=str,
        default="serial",
        help="reranking methods after retrival (need --use_rag as prerequisite). serial:first 3, hybrid:rerank+random choose 3.",
        choices=["serial", "hybrid"],
    )
    argparser.add_argument(
        "--rerag", 
        action="store_true", 
        help="reuse retrival result for fast re-experiment (need --use_rag as prerequisite)"
    )
    argparser.add_argument(
        "--check_method",
        type=str,
        default="both",
        choices=["both", "checksum", "checkelem"],
        help="correctness checking method: 'both' (checksum + element-wise, default), "
             "'checksum' (checksum only, faster), 'checkelem' (element-wise only). "
             "Use 'both' for the full paper reproduction.",
    )
    argparser.add_argument(
        "--llm",
        type=str,
        default="gpt-4o",
        help="choose llm. Deepseek-v3 means deepseek-v3-0324 and gpt-4o means gpt-4o-2024-08-06)",
        choices=["gpt-4o", "deepseek-r1", "deepseek-v3"],
    )
    argparser.add_argument(
        "--es_host", type=str, default="http://localhost:9200"
    )
    argparser.add_argument(
        "-i", 
        "--index_name", 
        type=str, 
        default="looprag", 
        choices=["looprag", "colagen", "plcg"], 
        help="TODO: choose another name for our loop generator, use 'looprag' temporarily"
    )
    argparser.add_argument(
        "--redo", 
        type = str,
        default=None,
        help="regenerate final or recheck the execution results",
        choices=["refinal", "recheck"]
    )
    
    args = argparser.parse_args()
    
    # 参数合法性校验
    if args.example_num > args.search_size:
        print(f"Error: --example_num ({args.example_num}) cannot be greater than --search_size ({args.search_size}).")
        exit(1)

    max_combinations = comb(args.search_size, args.example_num)
    if args.method_num > max_combinations:
        print(f"Error: --method_num ({args.method_num}) requires at least {args.method_num} combinations, "
            f"but C({args.search_size}, {args.example_num}) = {max_combinations} is insufficient.")
        exit(1)

    if args.example_num <= 0 or args.search_size <= 0 or args.method_num <= 0:
        print("Error: --search_size, --example_num, and --method_num must all be positive integers.")
        exit(1)
    
    if args.redo == "refinal":
        from LOOPRAG_refinal import main
        main(args)
    elif args.redo == "recheck":
        from LOOPRAG_recheck import main
        main(args)
    else:
        main(args)
