import json
import os
import argparse
from deal_data import *


def process_polybench_pluto(config):
    """处理 polybench pluto 数据集"""
    ori_dir = "./data/raw_data/benchmark/polybench"
    query_path = "./data/raw_data/rag_polybench_30.json"
    with open(query_path) as f:
        queries = json.load(f)

    results = {}
    for i, query in enumerate(queries):
        filename = query["filename"]
        print(i, filename)
        basename = os.path.basename(filename)
        
        # pluto代码路径
        pluto_code_path = f"./experiment_results/polybench/pluto_code/{basename}.pluto.c"
        output_path = f"./experiment_results/polybench/pluto_code/{basename}_pluto.{config['suffix']}.out"
        
        # 获取原始文件路径用于头文件
        original_path = os.path.join(ori_dir, filename + ".check.c")
        
        compile_result = polybench_compile(
            file_path=pluto_code_path,
            header_path=os.path.dirname(original_path),
            polybench_header_path=os.path.join(ori_dir, "utilities"),
            output_path=output_path,
            compiler=config["compiler"]
        )
        
        if compile_result:
            print(f"Compile failed on {filename}: {compile_result}")
            results[filename] = [float("inf")]
            continue
            
        flag, output, results[filename] = polybench_execute(
            exec_path=output_path,
            mode="time",
            timeout=600,
        )
        
        if not flag:
            print(f"execution failed: {output}\n")
    
    with open(f"./experiment_results/polybench/polybench_pluto_time.{config['suffix']}.json", "w") as f:
        json.dump(results, f, indent=4)


def process_tsvc_pluto(config):
    """处理 tsvc pluto 数据集"""
    ori_dir = "./data/raw_data/benchmark/tsvc/cfiles"
    query_path = "./data/raw_data/rag_tsvc_84.json"
    with open(query_path) as f:
        queries = json.load(f)

    results = {}
    for i, query in enumerate(queries):
        filename = query["filename"]
        print(i, filename)
        basename = os.path.basename(filename)
        
        # pluto代码路径
        pluto_code_path = f"./experiment_results/tsvc/pluto_code/{basename}.pluto.c"
        output_path = f"./experiment_results/tsvc/pluto_code/{basename}_pluto.{config['suffix']}.out"
        
        compile_result = tsvc_compile(
            file_path=pluto_code_path,
            tsvc_header_path=ori_dir,
            output_path=output_path,
            compiler=config["compiler"]
        )
        
        if compile_result:
            print(f"Compile failed on {filename}: {compile_result}")
            results[filename] = [float("inf")]
            continue
            
        flag, output, results[filename] = tsvc_execute(
            exec_path=output_path,
            mode="time",
            timeout=600,
        )
        
        if not flag:
            print(f"execution failed: {output}\n")
    
    with open(f"./experiment_results/tsvc/tsvc_pluto_time.{config['suffix']}.json", "w") as f:
        json.dump(results, f, indent=4)


def process_lore_pluto(config):
    """处理 lore pluto 数据集"""
    ori_dir = "./data/raw_data/benchmark/LORE_artificial"
    query_path = "./data/raw_data/rag_lore_49.json"
    with open(query_path) as f:
        queries = json.load(f)

    results = {}
    for i, query in enumerate(queries):
        filename = query["filename"]
        print(i, filename)
        basename = os.path.basename(filename)
        
        # pluto代码路径
        pluto_code_path = f"./experiment_results/lore/pluto_code/{basename}.pluto.c"
        output_path = f"./experiment_results/lore/pluto_code/{basename}_pluto.{config['suffix']}.out"
        
        compile_result = lore_compile(
            file_path=pluto_code_path,
            lore_header_path=ori_dir,
            output_path=output_path,
            compiler=config["compiler"]
        )
        
        if compile_result:
            print(f"Compile failed on {filename}: {compile_result}")
            results[filename] = [float("inf")]
            continue
            
        flag, output, results[filename] = lore_execute(
            exec_path=output_path,
            mode="time",
            timeout=600,
        )
        
        if not flag:
            print(f"execution failed: {output}\n")
    
    with open(f"./experiment_results/lore/lore_pluto_time.{config['suffix']}.json", "w") as f:
        json.dump(results, f, indent=4)


if __name__ == "__main__":
    argparser = argparse.ArgumentParser()
    argparser.add_argument(
        "-b", "--benchmark", 
        type=str, 
        default="polybench",
        choices=["polybench", "lore", "tsvc"], 
        help="选择要处理的基准测试数据集", 
    )
    argparser.add_argument(
        "-c", "--compiler", 
        type=str, 
        default="gcc-15", 
        choices=["gcc-15", "clang-20", "icx", "graphite", "polly"], 
        help="选择使用的编译器", 
    )
    args = argparser.parse_args()

    # 配置后缀
    suffix = ""
    if "graphite" in args.compiler:
        suffix = "gcc-15_graphite"
    elif "polly" in args.compiler:
        suffix = "clang-20_polly"
    else:
        suffix = args.compiler

    config = {
        "compiler": args.compiler,
        "suffix": suffix
    }

    # 处理器映射
    processors = {
        "polybench": process_polybench_pluto,
        "lore": process_lore_pluto,
        "tsvc": process_tsvc_pluto
    }
    
    processors[args.benchmark](config)
