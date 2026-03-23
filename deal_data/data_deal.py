import re
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional, Union, Any

############################################
def extract_code_and_text(text):
# 匹配文本说明
    text_pattern = re.compile(r'###([\s\S]*?)```c')
    text_blocks = text_pattern.findall(text)

    # 匹配代码块
    code_pattern = re.compile(r'```c([\s\S]*?)```')
    code_blocks = code_pattern.findall(text)


    print("Text Blocks:")
    print(text_blocks)

    print("\nCode Blocks:")
    print(code_blocks)
    codes=[]
    for code,text in zip(code_blocks,text_blocks):
        codes.append("/*"+text+"*/"+code)
    return codes

def extract_and_concatenate(text):
    # 正则表达式匹配 ```c 和 ``` 包围的内容
    pattern = r'```c(.*?)```'
    
    # 提取匹配的内容
    code_blocks = re.findall(pattern, text, re.DOTALL)
    
    
    # 使用正则表达式替换提取的部分为空字符串
    remaining_text = re.sub(pattern, '', text, flags=re.DOTALL)
    
    # 拼接剩余的内容并移除多余空白
    remaining_text = remaining_text.strip()
    code_with_text= "/*"+remaining_text+"*/\n"
    code_part = ""
    if code_blocks:
        code_part = code_blocks[0]
    code_with_text+=code_part
    # print("final_response:\n",code)
    return code_part, code_with_text

@dataclass
class BenchmarkResult:
    """封装基准测试结果的各个维度"""
    benchmark_id: int # benchmark在self.info_path内的序号
    benchmark_basename: str # benchmark名字
    demo_id: Dict[str, int] # 作为demo的examples id
    pass_compile_1st: Dict[str, bool]  # 第一次编译是否通过
    pass_compile_2nd: Dict[str, bool]  # 第二次编译是否通过（第一次通过时无意义）
    pass_exec: Dict[str, bool]        # 执行是否通过
    pass_checksum: Dict[str, bool]    # 校验和是否匹配
    pass_checkelem: Dict[str, bool]        # 元素级检查是否通过
    exec_time_all: Dict[str, List[float]] # 执行时间(多次)记录
    opt_codes: Dict[str, str]         # 优化后的代码
    
    def to_dict(self, keys = None) -> Dict[str, Any]:
        """将对象转换为字典（可选字段过滤）"""
        if keys:
            output_dict = {}
            for key in keys:
                if hasattr(self, key):  # 检查属性是否存在
                    output_dict[key] = getattr(self, key)
                else:
                    raise ValueError(f"Invalid key: '{key}' is not a valid attribute")
            return output_dict
        else:
            return {
                "benchmark_id": self.benchmark_id,
                "benchmark_basename": self.benchmark_basename,
                "demo_id": self.demo_id, 
                "pass_compile_1st": self.pass_compile_1st,
                "pass_compile_2nd": self.pass_compile_2nd,
                "pass_exec": self.pass_exec,
                "pass_checksum": self.pass_checksum,
                "pass_checkelem": self.pass_checkelem,
                "exec_time_all": self.exec_time_all,
                "opt_codes": self.opt_codes,
            }
        
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BenchmarkResult":
        """从字典重建对象（用于JSON加载）"""
        return cls(
            benchmark_id=data["benchmark_id"],
            benchmark_basename=data["benchmark_basename"],
            demo_id=data["demo_id"],
            pass_compile_1st=data["pass_compile_1st"],
            pass_compile_2nd=data["pass_compile_2nd"],
            pass_exec=data["pass_exec"],
            pass_checksum=data["pass_checksum"],
            pass_checkelem=data["pass_checkelem"],
            exec_time_all=data["exec_time_all"],
            opt_codes=data["opt_codes"],
        )