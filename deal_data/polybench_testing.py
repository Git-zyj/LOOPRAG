
import os
import re
import json
import math
from typing import Tuple, Union, List, Optional, Any
from .settings import *
import numpy as np
import datetime

# Unified PolyBench Functions
def polybench_compile(file_path: str, 
                     header_path: str, 
                     polybench_header_path: str, 
                     output_path: str, 
                     compiler: str = "gcc-15",
                     mode: str = "time",
                     timeout: int = TIMEOUT) -> Optional[str]:
    """
    Unified PolyBench compilation function.
    
    Args:
        mode: 
            "time" - for timing/checksum (default)
            "dump" - for array dumping/execution test
    """
    # size_file_path = "./data/raw_data/benchmark/polybench/size_of_param.json"
    # try:
    #     with open(size_file_path, 'r') as f:
    #         sizes = json.load(f)
    #         key = os.path.join(header_path[12:], os.path.basename(header_path))  # ./data/raw_data/benchmark/polybench/datamining/correlation -> datamining/correlation/correlation
    #         size_cmd = sizes.get(key, sizes.get(key.split('_')[0]))
    #         if size_cmd is None:
    #             raise ValueError(f"No size found for {key}")
    # except (FileNotFoundError, json.JSONDecodeError) as e:
    #     return str(e)
    size_cmd = ["-DEXTRALARGE_DATASET"] # TODO: change to above size later
    
    # Base compiler command
    cmd = [
        *get_compiler_cmd(compiler), 
        "-I", polybench_header_path,
        "-I", header_path,
        f"{polybench_header_path}/polybench.c",
        file_path,
    ]
    
    # Add mode-specific flags
    if mode == "time":
        cmd.extend(["-DPOLYBENCH_TIME", "-DPOLYBENCH_CHECKSUM_ARRAYS"])
    elif mode == "dump":
        cmd.append("-DPOLYBENCH_DUMP_ARRAYS")
    else:
        raise ValueError(f"Invalid mode: {mode}")
    
    cmd.extend(size_cmd)
    cmd.extend(["-lm", "-o", output_path])
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    success, output = run_subprocess(cmd, timeout)
    if not success:
        if output is None:
            return f"{timeout}s timeout"
        error_detail = (output.stderr or output.stdout or "").strip()
        return f"compile error ({output.returncode}):\n{error_detail}" \
            if error_detail else f"compile error ({output.returncode})"
    # TODO(warnings): both branches return None today (warnings are intentionally
    # ignored for now). Reserved for future warning-based compile feedback.
    return None if "warning" not in (output.stderr or "").lower() else None

def polybench_execute(exec_path: str, 
                     mode: str = "time",
                     ori_sum: Optional[List[float]] = None,
                     seed: int = 1,
                     timeout: int = TIMEOUT, 
                     exec_times: int = EXEC_TIMES) -> Tuple[bool, Union[bool, str, List[float]], List[float]]:
    """
    Unified PolyBench execution function.
    
    Args:
        mode:
            "time" - for timing/checksum (default)
            "dump" - for array dumping/execution test
    """
    cmd = [exec_path] if mode == "time" else [exec_path, str(seed)]
    
    success, output = run_subprocess(cmd, timeout)
    if not success:
        return (False, f"exec error: {output.returncode}" if output else f"{timeout}s timeout", [float("inf")])
    
    if mode == "time":
        pattern = r'begin dump: (\w+)(.*?)end   dump: \1'
        res = re.findall(pattern, output.stderr, re.DOTALL)
        sums = [float(r[1].split()[-1]) for r in res]
        
        if ori_sum is None:
            times = []
            for _ in range(exec_times):
                _, output = run_subprocess(cmd, timeout)
                if output:
                    if not output.returncode:
                        times.append(float(output.stdout.split("\n")[0]))
                    else:
                        raise ValueError("error in time extraction")
                else:
                    print(f"{timeout}s timeout due to variation after 1st exec")
            return (True, sums, times)
        
        if not all(np.isclose(s1, s2, equal_nan=True) for s1, s2 in zip(sums, ori_sum)):
            print(f"checksum result: {sums}\noriginal sum: {ori_sum}")
            return (True, False, [float("inf")])
        
        times = []
        for _ in range(exec_times):
            _, output = run_subprocess(cmd, timeout)
            if output:
                if not output.returncode:
                    times.append(float(output.stdout.split("\n")[0]))
                else:
                    raise ValueError("error in time extraction")
            else:
                print(f"{timeout}s timeout due to variation after 1st exec")
        return (True, True, times)
    
    else:  # mode == "dump"
        if output and output.stderr:
            try:
                pattern = r'begin dump: (\w+)(.*?)end   dump: \1'
                res = re.findall(pattern, output.stderr, re.DOTALL)
                output_dump = [r[1] for r in res]
            except:
                raise ValueError("format error for dump arrays extraction")
        else:
            output_dump = ["No output for dump arrays"]
            
        return (True, output_dump, [])

# PolyBench Element-wise Comparison
def check_single_polybench_code(tmp_ori_output: str, tmp_opt_file_path: str, 
                              idx: str, init_id: int, store_fail: bool = False, include_inf: bool = False, timeout: int = TIMEOUT) -> bool|None:
    """Check if two PolyBench codes produce the same output."""
    
    # Optimized code execution
    tmp_opt_output_path = tmp_opt_file_path[:-1] + "out" # os.path.join(opt_dirname, f"{filename}_temp{TIME_TEMP}_opt.c")
    compile_result = polybench_compile(
        tmp_opt_file_path,
        os.path.dirname(tmp_opt_file_path),
        './data/raw_data/benchmark/polybench/utilities', # TODO: create a class to get shared information during compile and execute
        tmp_opt_output_path,
        mode="dump",
        timeout=timeout,
    )
    if compile_result is not None:  # Error or warning
        print("tmp opt compile error")
        return False
        
    flag, tmp_opt_output, _ = polybench_execute(tmp_opt_output_path, mode="dump", timeout=timeout)
    if not flag:
        print("tmp opt exec failed")
        return False
    
    # Clean up
    os.remove(tmp_opt_file_path)
    os.remove(tmp_opt_output_path)
    
    # Compare outputs
    if tmp_ori_output == tmp_opt_output:
        for s in tmp_ori_output:
            if "inf" in s or "nan" in s:
                print("pass elemwise with inf or nan")
                return include_inf
            print("pass elemwise")
        return True
    
    # Fall back to relative tolerance comparison if direct comparison fails
    print("need compare by tolerance")
    if dump_compare_by_relative_tolerance(tmp_ori_output, tmp_opt_output):
        print("pass elemwise with tolerance")
        return True
    else:
        if store_fail:
            file_single_name = os.path.basename(tmp_opt_file_path).split('.')[0].rsplit('_', 1)[0]
            opt_res_path = f"experiment_results/polybench/elem_results/{file_single_name}_{idx}_{init_id}_opt.json"
            
            with open(opt_res_path, 'w') as f:
                json.dump(tmp_opt_output, f)
                
            print(f"{init_id}th opt elemwise results of {file_single_name}_{idx} stored in {opt_res_path}")
        return False

def polybench_elemwise(opt_path: str, store_fail: bool = False, timeout: int = TIMEOUT) -> bool:
    """Element-wise comparison of PolyBench codes."""
    basename = os.path.basename(opt_path)
    filename_idx = basename.split('.')[0]
    filename, idx = filename_idx.rsplit('_', 1) # split _ from right once
    opt_dirname = os.path.dirname(opt_path)
    
    input_path = './data/elemwise/polybench_init_25.json'
    ori_result_path = f"./experiment_results/polybench/elem_results/{filename}.json"
    try:
        with open(input_path, 'r') as f1, open(opt_path, 'r') as f2, open(ori_result_path, 'r') as f3:
            json_data = json.load(f1)
            opt_code = f2.read()
            ori_elem_result = json.load(f3)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        raise e

    code_list = json_data[filename + ".check.c"]['init_func']
    for i in range(3): # len(code_list)  
        # Extract and replace initialization code
        new_opt_code = replace_initial_code(opt_code, code_list[i], "static\nvoid init_array")
        
        # Write temporary files
        TIME_TEMP = datetime.datetime.now().strftime('%d%H%M%S')
        new_opt_path = os.path.join(opt_dirname, f"{filename}_temp{TIME_TEMP}_opt.c")
        with open(new_opt_path, 'w') as f:
            f.write(new_opt_code)
        
        # get ori element-wise result
        tmp_ori_output = ori_elem_result[str(i)]
        
        # Check results
        flag = check_single_polybench_code(
            tmp_ori_output=tmp_ori_output, 
            tmp_opt_file_path=new_opt_path, 
            idx=idx,
            init_id=i,
            store_fail=store_fail, 
            include_inf=True,
            timeout=timeout,
        )
        
        if flag == False:
            return False
        
    return True

if __name__ == "__main__":
    # Example usage
    pass
