from deal_data import *
import json
import os
import argparse
from typing import Dict, Any, Callable, List
from pathlib import Path


class OriBenchmarkProcessor:
    """基准测试处理器的基类"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.times = {}
    
    def compile_and_execute(self, data: Dict[str, Any], 
                          file_path: str, 
                          output_path: str,
                          compile_func: Callable,
                          execute_func: Callable,
                          compile_kwargs: Dict[str, Any] = None) -> bool:
        """通用的编译和执行流程"""
        filename = data["filename"]
        print(f"Processing {filename}")
        
        # 设置默认参数
        if compile_kwargs is None:
            compile_kwargs = {}
        
        # 编译
        if compile_result := compile_func(
            file_path=file_path,
            output_path=output_path,
            compiler=self.config["compiler"],
            **compile_kwargs
        ):
            print(f"Compile failed on {filename}: {compile_result}")
            data["ori_sum"], self.times[filename] = False, [float("inf")]
            return False
        
        # 执行
        _, data["ori_sum"], self.times[filename] = execute_func(
            exec_path=output_path,
            mode="time",
            timeout=600,
        )
        return True
    
    def save_results(self, rag_query_path: str, datas: List[Dict[str, Any]], 
                    time_filename: str):
        """保存处理结果"""
        # 保存时间数据
        time_dir = Path(f"./experiment_results/{time_filename}")
        time_dir.mkdir(exist_ok=True)
        
        time_file = time_dir / f"{time_filename}_ori_time.{self.config['suffix']}.json"
        with open(time_file, "w") as f:
            json.dump(self.times, f, indent=4)
        
        # 保存带输出的查询数据
        rag_path = Path(rag_query_path)
        output_path = rag_path.parent / f"{rag_path.stem}_ori{rag_path.suffix}"
        
        try:
            with open(output_path, "x") as f:
                json.dump(datas, f, indent=4)
        except FileExistsError:
            if "gcc" in self.config["compiler"]:
                # 检查现有文件内容
                try:
                    with open(output_path, "r") as f:
                        datas_old = json.load(f)
                except (json.JSONDecodeError, IOError):
                    datas_old = None
                
                if datas_old != datas:
                    print(f"File {output_path} exists but differs. Saving to temp file.")
                    temp_path = rag_path.parent / f"{rag_path.stem}_ori_tmp{rag_path.suffix}"
                    with open(temp_path, "w") as f:
                        json.dump(datas, f, indent=4)
        except IOError as e:
            print(f"Failed to write file {output_path}: {e}")
            # 尝试保存到临时文件
            temp_path = rag_path.parent / f"{rag_path.stem}_ori_error{rag_path.suffix}"
            with open(temp_path, "w") as f:
                json.dump(datas, f, indent=4)


def process_polybench(config: Dict[str, Any]):
    """处理 polybench 数据集"""
    processor = OriBenchmarkProcessor(config)
    ori_dir = "./data/raw_data/benchmark/polybench"
    out_dir = "experiment_results/polybench"
    rag_query_path = "./data/raw_data/rag_polybench_30.json"
    
    with open(rag_query_path) as f:
        datas = json.load(f)
    
    for data in datas:
        filename = data["filename"]
        file_path = os.path.join(ori_dir, filename + ".check.c")
        output_path = os.path.join(out_dir, f"{filename}_ori.{config['suffix']}.out")
        
        processor.compile_and_execute(
            data=data,
            file_path=file_path,
            output_path=output_path,
            compile_func=polybench_compile,
            execute_func=polybench_execute,
            compile_kwargs={
                "header_path": os.path.dirname(file_path),
                "polybench_header_path": os.path.join(ori_dir, "utilities")
            }
        )
    
    processor.save_results(rag_query_path, datas, "polybench")


def process_tsvc(config: Dict[str, Any]):
    """处理 tsvc 数据集"""
    processor = OriBenchmarkProcessor(config)
    ori_dir = "./data/raw_data/benchmark/tsvc/cfiles"
    out_dir = "experiment_results/tsvc"
    rag_query_path = "./data/raw_data/rag_tsvc_84.json"
    
    with open(rag_query_path) as f:
        datas = json.load(f)
    
    for data in datas:
        filename = data["filename"]
        file_path = os.path.join(ori_dir, filename + ".check.c")
        output_path = os.path.join(out_dir, f"{filename}_ori.{config['suffix']}.out")
        
        processor.compile_and_execute(
            data=data,
            file_path=file_path,
            output_path=output_path,
            compile_func=tsvc_compile,
            execute_func=tsvc_execute,
            compile_kwargs={"tsvc_header_path": ori_dir}
        )
    
    processor.save_results(rag_query_path, datas, "tsvc")


def process_lore(config: Dict[str, Any]):
    """处理 lore 数据集"""
    processor = OriBenchmarkProcessor(config)
    ori_dir = "./data/raw_data/benchmark/LORE_artificial"
    out_dir = "experiment_results/lore"
    rag_query_path = "./data/raw_data/rag_lore_49.json"
    
    with open(rag_query_path) as f:
        datas = json.load(f)
    
    for data in datas:
        filename = data["filename"]
        file_path = os.path.join(ori_dir, filename + ".check.c")
        output_path = os.path.join(out_dir, f"{filename}_ori.{config['suffix']}.out")
        
        processor.compile_and_execute(
            data=data,
            file_path=file_path,
            output_path=output_path,
            compile_func=lore_compile,
            execute_func=lore_execute,
            compile_kwargs={"lore_header_path": ori_dir}
        )
    
    processor.save_results(rag_query_path, datas, "lore")


def main():
    """主函数"""
    argparser = argparse.ArgumentParser(description="源代码基准测试数据处理工具")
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
    compiler_map = {
        "graphite": "gcc-15_graphite",
        "polly": "clang-20_polly"
    }
    
    suffix = compiler_map.get(args.compiler, args.compiler)

    config = {
        "compiler": args.compiler,
        "suffix": suffix
    }

    # 处理器映射
    processors = {
        "polybench": process_polybench,
        "lore": process_lore,
        "tsvc": process_tsvc
    }
    
    try:
        processors[args.benchmark](config)
        print(f"处理完成: {args.benchmark}")
    except KeyError:
        print(f"错误: 不支持的基准测试 {args.benchmark}")
    except Exception as e:
        print(f"处理过程中发生错误: {e}")


if __name__ == "__main__":
    main()
