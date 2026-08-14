import json
import os
import math
from typing import Tuple, Union, List, Optional, Any
from .settings import *
import datetime

# Unified TSVC Functions
def tsvc_compile(file_path: str,
                tsvc_header_path: str,
                output_path: str, 
                common_path: str = None, 
                compiler: str = "gcc-15",
                mode: str = "time",
                timeout: int = TIMEOUT) -> Optional[str]:
    """
    Unified TSVC compilation function.
    
    Args:
        mode:
            "time" - for timing/checksum (default)
            "dump" - for array dumping/execution test
    """
    if common_path is None:
        common_path = os.path.join(tsvc_header_path, "common.c")
        
    cmd = [
        *get_compiler_cmd(compiler), 
        "-I", tsvc_header_path,
        os.path.join(tsvc_header_path, "dummy.c"),
        common_path,
        file_path,
        "-lm",
    ]
    
    # Add mode-specific flags
    if mode == "time":
        pass # contain checksum in original cmd
    elif mode == "dump":
        cmd.append("-DTSVC_DUMP_ARRAYS")
    else:
        raise ValueError(f"Invalid mode: {mode}")
    
    cmd.extend(["-o", output_path])
    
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

def tsvc_execute(exec_path: str,
                mode: str = "time",
                ori_sum: Optional[List[float]] = None,
                timeout: int = TIMEOUT, 
                exec_times: int = EXEC_TIMES) -> Tuple[bool, Union[bool, str, List[float]], List[float]]:
    """
    Unified TSVC execution function.
    
    Args:
        mode:
            "time" - for timing/checksum (default)
            "dump" - for array dumping/execution test
    """
    cmd = [exec_path]
    
    success, output = run_subprocess(cmd, timeout)
    if not success:
        return (False, f"exec error: {output.returncode}" if output else f"{timeout}s timeout", [float("inf")])
    
    if mode == "time":
        sums = [float(output.stdout.split("\n")[1].split("\t")[-1])]
        
        if ori_sum is None:
            times = []
            for _ in range(exec_times):
                _, output = run_subprocess(cmd, timeout)
                if output:
                    if not output.returncode:
                        times.append(float(output.stdout.split("\n")[1].split("\t")[1]))
                    else:
                        raise ValueError("error in time extraction")
                else:
                    print(f"{timeout}s timeout due to variation after 1st exec")
            return (True, sums, times)
        
        if not all(math.isclose(s1, s2) for s1, s2 in zip(sums, ori_sum)):
            print(f"checksum result: {sums}\noriginal sum: {ori_sum}")
            return (True, False, [float("inf")])
        
        times = []
        for _ in range(exec_times):
            _, output = run_subprocess(cmd, timeout)
            if output:
                if not output.returncode:
                    times.append(float(output.stdout.split("\n")[1].split("\t")[1]))
                else:
                    raise ValueError("error in time extraction")
            else:
                print(f"{timeout}s timeout due to variation after 1st exec")
        return (True, True, times)
    
    else:  # mode == "dump"
        output_dump = [output.stderr] if output and output.stderr else ["No output for dump arrays"]
        return (True, output_dump, [])

# TSVC Element-wise Comparison
def check_single_tsvc_code(tmp_ori_output: str, 
                         tmp_opt_file_path: str, 
                         common_path: str,
                         idx: str, 
                         init_id: int, 
                         store_fail: bool = False, 
                         include_inf: bool = False, 
                         timeout: int = TIMEOUT) -> bool:
    """Check if two TSVC codes produce the same output."""
        
    # Optimized code execution
    tmp_opt_output_path = tmp_opt_file_path[:-1] + "out"
    compile_result = tsvc_compile(
        file_path=tmp_opt_file_path,
        tsvc_header_path='./data/raw_data/benchmark/tsvc/cfiles',
        output_path=tmp_opt_output_path,
        common_path=common_path, 
        mode="dump", 
        timeout=timeout, 
    )
    if compile_result is not None:  # Error or warning
        print(f"tmp opt compile error:\n{compile_result}")
        return False
        
    flag, tmp_opt_output, _ = tsvc_execute(tmp_opt_output_path, mode="dump", timeout=timeout)
    if not flag:
        print("tmp opt exec failed")
        return False
    
    # Clean up
    os.remove(tmp_opt_output_path)
    
    # Compare outputs
    if tmp_ori_output == tmp_opt_output:
        if "inf" in tmp_ori_output or "nan" in tmp_ori_output:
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
            opt_res_path = f"experiment_results/tsvc/elem_results/{file_single_name}_{idx}_{init_id}_opt.txt"
            
            with open(opt_res_path, 'w') as f:
                f.write(tmp_opt_output)
                
            print(f"{init_id}th opt elemwise results of {file_single_name}_{idx} stored in {opt_res_path}")
        return False


def tsvc_elemwise(opt_path: str, 
                 store_fail: bool = False, 
                 timeout: int = TIMEOUT) -> bool:
    """Run element-wise comparison for TSVC benchmarks."""
    basename = os.path.basename(opt_path)
    filename_idx = basename.split('.')[0]
    filename, idx = filename_idx.rsplit('_', 1) # split _ from right once
    opt_dirname = os.path.dirname(opt_path)
    
    input_path = './data/elemwise/set1d_init.json'
    template_path = './data/raw_data/benchmark/tsvc/cfiles/common_template.c'
    ori_result_path = f"./experiment_results/tsvc/elem_results/{filename}.json"
    
    try:
        with open(input_path, 'r') as f1, open(template_path, 'r') as f2, open(ori_result_path, 'r') as f3:
            json_data = json.load(f1)
            template = f2.read()
            ori_elem_result = json.load(f3)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        return False
    
    code_list = json_data.get(f"{filename}.check.c", [])
    for i in range(3): # len(code_list)
        # Extract and replace initialization code
        new_code = replace_initial_code(template, code_list[i], "void set_1d_array", latter=True) 
        
        TIME_TEMP = datetime.datetime.now().strftime('%d%H%M%S')
        temp_path = f"{opt_dirname}/{filename}_temp{TIME_TEMP}.c"

        with open(temp_path, 'w') as f:
            f.write(new_code)
        
        # get ori element-wise result
        tmp_ori_output = ori_elem_result[str(i)]
        
        flag = check_single_tsvc_code(
            tmp_ori_output=tmp_ori_output,
            tmp_opt_file_path=opt_path,
            common_path=temp_path,
            idx=idx,
            init_id=i,
            store_fail=store_fail,
            include_inf=True,
            timeout=timeout,
        )
        
        # Clean up
        os.remove(temp_path)
        
        if not flag:
            return False
            
    return True
