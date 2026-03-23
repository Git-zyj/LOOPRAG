from typing import Tuple, Union, List, Optional
import subprocess
import numpy as np
import json
import os

# Constants
EXEC_TIMES = 3  # 5 # for average mean calculation
TIMEOUT = 120 # 60
COMPILER_OPTIONS = {
    'gcc': ['gcc', '-fopenmp', '-O3'],
    'gcc-15': ['gcc-15', '-fopenmp', '-O3'],
    'clang': ['clang', '-fopenmp', '-O3'],
    'clang-20': ['clang-20', '-fopenmp', '-O3'],
    'polly': ['clang-20', '-fopenmp', '-O3', '-mllvm', '-polly', '-mllvm', '-polly-parallel', '-mllvm', '-polly-tiling'],
    'icx': ['icx', '-qopenmp', '-O3'],
    'graphite': ['gcc-15', '-fopenmp', '-O3', '-floop-nest-optimize', '-floop-parallelize-all']
}

def get_compiler_cmd(compiler: str) -> List[str]:
    """Get the appropriate compiler command based on the compiler name."""
    return COMPILER_OPTIONS.get(compiler, COMPILER_OPTIONS['gcc-15'])

def run_subprocess(cmd: List[str], timeout=TIMEOUT) -> Tuple[bool, Optional[subprocess.CompletedProcess]]:
    """Run a subprocess command with timeout handling."""
    try:
        output = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (True, output) if not output.returncode else (False, output)
    except subprocess.TimeoutExpired:
        return (False, None)
    
def dump_compare_by_relative_tolerance(
    output: Optional[List[str]], 
    output_opt: Optional[List[str]],
) -> bool:
    """Compare two outputs with relative tolerance."""
    def parse_numbers(lst: List[str]) -> List[List[float]]:
        return [
            [float(x) for x in line.strip().split() if x] 
            for line in lst if line.strip()
        ]
            
    output_list = parse_numbers(output)
    opt_output_list = parse_numbers(output_opt)
    
    if len(output_list) != len(opt_output_list):
        print("not equal in amount of arrays")
        return False
    
    for arr1, arr2 in zip(output_list, opt_output_list):
        if len(arr1) != len(arr2):
            print("not equal in array size")
            return False
        if not np.allclose(arr1, arr2, equal_nan=True):
            print("not equal in number")
            return False
    return True

def extract_initial_code(code: str, start_symbol: str, end_symbol: str, 
                        entry: str = "static void init_array", 
                        include_symbol: bool = False, 
                        latter: bool = False) -> Tuple[Optional[str], Optional[int], Optional[int]]:
    """Extract code block between symbols."""
    start_index = code.find(entry)
    if latter:
        start_index = code.find(entry, start_index + 1)
    if start_index == -1:
        return None, None, None

    num = 0
    flag = False
    for i in range(start_index, len(code)):
        if code[i] == start_symbol:
            num += 1
            if not flag: 
                start_symbol_index = i
            flag = True
        elif code[i] == end_symbol:
            num -= 1
        if flag and num == 0:
            end_index = i
            end_symbol_index = end_index
            if include_symbol:
                return code[start_index: end_index+1], start_index, end_index
            return code[start_symbol_index+1: end_symbol_index], start_symbol_index, end_symbol_index
    return None, None, None

def replace_initial_code(code: str, new_func: str, func_name: str, latter: bool = False) -> str:
    """Replace initialization code in a function."""
    _, func_start, func_end = extract_initial_code(
        code, "{", "}", func_name, include_symbol=True, latter=latter)
    if func_start is None or func_end is None:
        return code
    
    code_list = list(code)  # 字符串转列表
    code_list[func_start:func_end+1] = list(new_func)  # 切片赋值
    new_code = "".join(code_list)  # 重新拼接成字符串
    return new_code