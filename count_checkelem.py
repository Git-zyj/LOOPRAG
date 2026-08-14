from deal_data import *
import argparse
import os
import json
from typing import List

def compile_and_run(benchmark: str, source_path: str, common_path: str = None) -> List[str]:
    """Compile and run a source, returning dump output."""
    output_path = f"{source_path[:-2]}.out"  # .c -> .out
    
    # Compile
    if benchmark == "polybench":
        compile_result = polybench_compile(
            source_path,
            os.path.dirname(source_path),
            './data/raw_data/benchmark/polybench/utilities',
            output_path,
            mode="dump",
        )
    elif benchmark == "tsvc":
        compile_result = tsvc_compile(
            source_path,
            "./data/raw_data/benchmark/tsvc/cfiles",
            output_path,
            common_path=common_path,
            mode="dump",
        )
    elif benchmark == "lore":
        compile_result = lore_compile(
            source_path,
            './data/raw_data/benchmark/LORE_artificial',
            output_path,
            common_path=common_path,
            mode="dump",
        )
    
    if compile_result is not None:
        raise RuntimeError(f"Compilation failed: {compile_result}")
    
    # Execute
    if benchmark == "polybench":
        flag, dump_output, _ = polybench_execute(output_path, mode="dump", timeout=600)
    elif benchmark == "tsvc":
        flag, dump_output, _ = tsvc_execute(output_path, mode="dump", timeout=600)
    elif benchmark == "lore":
        flag, dump_output, _ = lore_execute(output_path, mode="dump", timeout=600)
    
    if not flag:
        print(f"error when calculate dump_output for {output_path} because of: {dump_output}")
    
    # Cleanup
    os.remove(output_path)
    return dump_output

def precompute_ori_dumps(benchmark: str, code_list: List[str], ori_path: str, cache_path: str):
    """
    Precompute dump outputs for all initialization codes in ori_path.
    store {init_id: dump_output} into cache_path for check element usage.
    """
    cache = {}
    ori_dirname = os.path.dirname(ori_path)
    if benchmark == "polybench":
        template_path = None
    elif benchmark == "tsvc":
        template_path = './data/raw_data/benchmark/tsvc/cfiles/common_template.c'
    elif benchmark == "lore":
        template_path = './data/elemwise/lore_template.c'
    
    with open(ori_path, 'r') as f:
        ori_code = f.read()
    
    for init_id, init_code in enumerate(code_list):
        try:
            # Create modified source
            if benchmark == "polybench":
                new_code = replace_initial_code(ori_code, init_code, "static\nvoid init_array")
                temp_path = os.path.join(ori_dirname, f"dump_{init_id}.c")
                common_path = None
                
                with open(temp_path, 'w') as f:
                    f.write(new_code)
            elif benchmark == "tsvc":
                with open(template_path, 'r') as f:
                    template = f.read()
                new_code = replace_initial_code(template, init_code, "void set_1d_array", latter=True)
                temp_path = ori_path
                common_path = os.path.join(ori_dirname, f"common_{init_id}.c")
            
                with open(common_path, 'w') as f:
                    f.write(new_code)
            elif benchmark == "lore":
                with open(template_path, 'r') as f:
                    template = f.read()
                new_code = replace_initial_code(template, init_code, "void init_array_1d")
                temp_path = ori_path
                common_path = os.path.join(ori_dirname, f"common_{init_id}.c")
            
                with open(common_path, 'w') as f:
                    f.write(new_code)
            
            # Get dump output
            dump_output = compile_and_run(benchmark, temp_path, common_path)
                
            cache[str(init_id)] = dump_output
            
            # Cleanup
            if benchmark == "polybench":
                os.remove(temp_path)
            elif benchmark == "tsvc":
                os.remove(common_path)
            elif benchmark == "lore":
                os.remove(common_path)
            
        except Exception as e:
            print(f"Failed precompute for init_id={init_id}: {e}")
            continue
    
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    with open(cache_path, 'w') as f:
        json.dump(cache, f)

def process_lore_elem():
    ori_dir = "./data/raw_data/benchmark/LORE_artificial"
    rag_query_path = "./data/raw_data/rag_lore_49.json"
    
    with open(rag_query_path) as f:
        datas = json.load(f)
    
    input_path = './data/elemwise/lore_init_25.json'
    with open(input_path, 'r') as f:
        json_data = json.load(f)
    
    for i, data in enumerate(datas):
        filename = data["filename"]
        print(i, filename)
        basename = os.path.basename(filename)

        file_path = os.path.join(ori_dir, filename + ".check.c")
        init_code_list = json_data[basename + ".check.c"]['code']
        elem_result_path = f"experiment_results/lore/elem_results/{basename}.json"

        precompute_ori_dumps("lore", init_code_list, file_path, elem_result_path)

def process_tsvc_elem():
    ori_dir = "./data/raw_data/benchmark/tsvc/cfiles"
    rag_query_path = "./data/raw_data/rag_tsvc_84.json"
    
    with open(rag_query_path) as f:
        datas = json.load(f)
    
    input_path = './data/elemwise/set1d_init.json'
    with open(input_path, 'r') as f:
        json_data = json.load(f)
    
    for i, data in enumerate(datas):
        filename = data["filename"]

        print(i, filename)
        
        basename = os.path.basename(filename)
        
        file_path = os.path.join(ori_dir, filename + ".check.c")
        init_code_list = json_data.get(f"{filename}.check.c", [])
        elem_result_path = f"experiment_results/tsvc/elem_results/{basename}.json"
    
        precompute_ori_dumps("tsvc", init_code_list, file_path, elem_result_path)

def process_polybench_elem():
    ori_dir = "./data/raw_data/benchmark/polybench"
    rag_query_path = "./data/raw_data/rag_polybench_30.json"
    
    with open(rag_query_path) as f:
        datas = json.load(f)
    
    input_path = './data/elemwise/polybench_init_25.json'
    with open(input_path, 'r') as f:
        json_data = json.load(f)
    
    for i, data in enumerate(datas):
        filename = data["filename"]
        print(i, filename)
        basename = os.path.basename(filename)
        
        file_path = os.path.join(ori_dir, filename + ".check.c")
        init_func_list = json_data[basename + ".check.c"]['init_func']
        elem_result_path = f"experiment_results/polybench/elem_results/{basename}.json"
        
        precompute_ori_dumps("polybench", init_func_list, file_path, elem_result_path)

if __name__ == "__main__":
    argparser = argparse.ArgumentParser()
    argparser.add_argument(
        "-b", "--benchmark", 
        type=str, 
        default="polybench",
        choices=["polybench", "tsvc", "lore"], 
        help="选择要处理的基准测试数据集", 
    )
    args = argparser.parse_args()
    
    # 处理器映射
    processors = {
        "polybench": process_polybench_elem,
        "tsvc": process_tsvc_elem,
        "lore": process_lore_elem,
    }
    
    processors[args.benchmark]()
