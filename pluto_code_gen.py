import subprocess
import os
import json
import argparse
import re
from collections import defaultdict



def compile_with_polycc(args):
    # Read benchmark list file
    if args.benchmark == "polybench":
        rag_query_path = "./data/raw_data/rag_polybench_30.json"
        ori_path = "./data/raw_data/benchmark/polybench"
    elif args.benchmark == "tsvc":
        rag_query_path = "./data/raw_data/rag_tsvc_84.json"
        ori_path = "./data/raw_data/benchmark/tsvc/cfiles"
        tmp_path = "./experiment_results/tsvc/pluto_code_tmp"
        

        def analyze_replacements(c_code):
            replacement_types = set()
            
            # 1. 检查并替换 iterations 后的 /
            if re.search(r'((iterations|LEN_1D|LEN_2D)\s*)(/)', c_code):
                replacement_types.add(1)
                c_code = re.sub(r'((iterations|LEN_1D|LEN_2D)\s*)(/)', r'\1_div_', c_code)
            
            # 2. 检查并替换 (real_t)
            if re.search(r'\(real_t\)', c_code):
                replacement_types.add(2)
                c_code = re.sub(r'\(real_t\)', '', c_code)
            
            # 3. 检查并替换 real_t* __restrict__
            if re.search(r'real_t\* __restrict__', c_code):
                replacement_types.add(3)
                c_code = re.sub(r'real_t\* __restrict__', '*', c_code)
            
            # 4. 检查并替换 real_t 定义
            if re.search(r'(real_t\s*)([^=]?)', c_code):
                replacement_types.add(4)
                c_code = re.sub(r'(real_t\s*)([^=]?)', r'\2', c_code)
            
            return c_code, replacement_types

        # 主处理流程
        replacement_report = defaultdict(list)

        with open(rag_query_path) as f:
            datas = json.load(f)
            
        for i, data in enumerate(datas):
            filename = data["filename"]
            with open(f"{ori_path}/{filename}.check.c", "r") as f:
                c_code = f.read()
                
            parts = re.split(r'(#pragma\s+scop.*?#pragma\s+endscop)', c_code, flags=re.DOTALL)

            file_replacements = set()
            
            # 处理每个部分
            for i in range(len(parts)):
                # 如果是 scop 区域（奇数索引）
                if i % 2 == 1:
                    modified_part, replacements = analyze_replacements(parts[i])
                    parts[i] = modified_part
                    file_replacements.update(replacements)
            
            # 记录该文件的替换情况
            if file_replacements:
                replacement_report[filename] = sorted(file_replacements)
            
            # 重新组合代码
            new_c_code = ''.join(parts)

            with open(f"{tmp_path}/{filename}.check.c", "w") as f:
                f.write(new_c_code)

        # 输出替换报告
        print("=== 替换报告 ===")
        for filename, replacements in replacement_report.items():
            print(f"{filename}: 进行了替换类型 {', '.join(map(str, replacements))}")
            
        if not replacement_report:
            print("没有文件需要进行替换")
                
        ori_path = tmp_path
        
    elif args.benchmark == "lore":
        rag_query_path = "./data/raw_data/rag_lore_49.json"
        ori_path = "./data/raw_data/benchmark/LORE_artificial"
    else:
        raise ValueError("no such benchmark.")
    
    
    with open(rag_query_path) as f:
        datas = json.load(f)

    for i, data in enumerate(datas):
        filename = data["filename"]
        code_source_path = os.path.join(ori_path, filename + ".check.c")
        if not os.path.exists(code_source_path):
            print(f"Warning: Source file not found - {code_source_path}")
            continue
        
        # Create target path (same directory with '_polycc' suffix)
        basename = os.path.basename(filename)
        os.makedirs(f"./experiment_results/{args.benchmark}/pluto_code", exist_ok=True)
        code_target_path = os.path.join(f"./experiment_results/{args.benchmark}/pluto_code", basename + ".pluto.c")
        
        # Build the command
        cmd = [
            args.polycc,
            code_source_path,
            "--tile",
            "--parallel",
            "--nocloogbacktrack",
            "-o",
            code_target_path
        ]
        
        # Execute with timeout
        try:
            print(f"{i}th pluto processing: {' '.join(cmd)}")
            result = subprocess.run(
                cmd,
                timeout=600,
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
        except subprocess.TimeoutExpired:
            print(f"Timeout expired for: {code_source_path}")
        except subprocess.CalledProcessError as e:
            print(f"Error processing {code_source_path}:")
            print(f"Return code: {e.returncode}")
            print(f"Error output: {e.stderr}")
        except Exception as e:
            print(f"Unexpected error processing {code_source_path}: {str(e)}")

    if args.benchmark == "tsvc":
        for i, data in enumerate(datas):
            filename = data["filename"]
            with open(f"./experiment_results/tsvc/pluto_code/{filename}.pluto.c", "r") as f:
                c_code = f.read()
                
            parts = re.split(r'(/\* Start of CLooG code \*/.*?/\* End of CLooG code \*/)', c_code, flags=re.DOTALL)
            
            # 处理每个部分
            for i in range(len(parts)):
                # 如果是 scop 区域（奇数索引）
                if i % 2 == 1:
                    parts[i] = re.sub(r'((iterations|LEN_1D|LEN_2D)\s*)(_div_)', r'\1/', parts[i])
            
            # 重新组合代码
            new_c_code = ''.join(parts)

            with open(f"./experiment_results/tsvc/pluto_code/{filename}.pluto.c", "w") as f:
                f.write(new_c_code)

if __name__ == "__main__":
    argparser = argparse.ArgumentParser(description='Process benchmarks with Pluto compiler')
    argparser.add_argument(
        "--polycc",
        type=str,
        default="polycc",
        help="path to the polycc executable of Pluto",
    )
    argparser.add_argument(
        "-b", "--benchmark", 
        type=str, 
        default="polybench",
        choices=["polybench", "lore", "tsvc"], 
        help="选择要处理的基准测试数据集", 
    )
    args = argparser.parse_args()
    compile_with_polycc(args)
