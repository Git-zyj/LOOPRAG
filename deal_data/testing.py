import os
import math
from typing import Tuple, Union, List, Optional
from .polybench_testing import *
from .lore_testing import *
from .tsvc_testing import *
from .settings import *

def benchmark_compile(benchmark: str, file_path: str, ori_path:str, output_path: str,
                      header_path: Optional[str] = None) -> Optional[str]:
    """Compile benchmark code based on the benchmark suite."""
    compile_functions = {
        "polybench": lambda: polybench_compile(
            file_path=file_path,
            header_path=header_path or os.path.dirname(file_path),
            polybench_header_path=os.path.join(ori_path, "utilities"),
            output_path=output_path
        ),
        "tsvc": lambda: tsvc_compile(
            file_path=file_path,
            tsvc_header_path=ori_path,
            output_path=output_path
        ),
        "lore": lambda: lore_compile(
            file_path=file_path,
            lore_header_path=ori_path,
            output_path=output_path
        )
    }
    
    return compile_functions[benchmark]()

def benchmark_checksum(benchmark: str, exec_path: str, ori_sum: Optional[List[float]] = None, timeout: int = TIMEOUT) -> Tuple[bool, Union[bool, str, List[float]], List[float]]:
    """Run benchmark checksum and timing tests."""
    checksum_functions = {
        "polybench": polybench_execute,
        "tsvc": tsvc_execute,
        "lore": lore_execute
    }
    
    if benchmark not in checksum_functions:
        raise ValueError(f"No such benchmark suite: {benchmark}")
    
    return checksum_functions[benchmark](exec_path=exec_path, mode="time", ori_sum=ori_sum, timeout=timeout)

def benchmark_elemwise(benchmark: str, opt_file_path: str, timeout: int = TIMEOUT) -> bool:
    """Run element-wise benchmark comparison."""
    elemwise_functions = {
        "polybench": polybench_elemwise,
        "tsvc": tsvc_elemwise,
        "lore": lore_elemwise
    }
    
    store_fail = False # True
    
    if benchmark not in elemwise_functions:
        raise ValueError(f"No such benchmark suite: {benchmark}")
    
    return elemwise_functions[benchmark](opt_file_path, store_fail, timeout)
