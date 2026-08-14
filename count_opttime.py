from deal_data import *
import json
import os
import argparse
import pandas as pd

today = datetime.datetime.now().strftime('%y%m%d')

def process_polybench(config):
    """处理 polybench 数据集"""
    ori_dir = "./data/raw_data/benchmark/polybench"
    opt_dir = "./experiment_results/polybench/opt_files"
    rag_query_path = "./data/raw_data/rag_polybench_30.json"
    with open(rag_query_path) as f:
        datas = json.load(f)

    df_id = pd.read_csv(f"./experiment_results/polybench/time_polybench_{config['date']}.csv", index_col=0)

    times = {}
    for i, data in enumerate(datas):
        filename = data["filename"]
        print(i, filename)
    
        row_file = df_id[df_id["filename"] == os.path.basename(filename)]
        # print(row_file)
        if row_file[f"time_{config['suffix']}"].iloc[0] == np.inf:
            times[filename] = [float("inf")]
            continue

        id = row_file[f"id_{config['suffix']}"].iloc[0]
        
        file_path = os.path.join(opt_dir, f"{filename}_{id}.{config['suffix']}.c")
        output_path = os.path.join(opt_dir, f"{filename}_{id}.{config['suffix']}.{config['compiler_suffix']}.out")
        
        
        
        if (compile_result := polybench_compile(
            file_path=file_path,
            header_path=os.path.join(ori_dir, os.path.dirname(filename)),
            polybench_header_path=os.path.join(ori_dir, "utilities"),
            output_path=output_path,
            compiler=config["compiler"],
        )):
            print(f"compile fail on {filename}: {compile_result}")
            data["ori_sum"], times[filename] = False, [float("inf")]
            continue

        _, data["ori_sum"], times[filename] = polybench_execute(
            exec_path=output_path,
            mode="time",
            timeout=600,
        )
        
    with open(f"./experiment_results/polybench/polybench_{config['suffix']}_{today}.{config['compiler_suffix']}.json", "w") as f:
        json.dump(times, f)

def process_tsvc(config):
    """处理 tsvc 数据集"""
    ori_dir = "./data/raw_data/benchmark/tsvc/cfiles"
    opt_dir = "./experiment_results/tsvc/opt_files"
    rag_query_path = "./data/raw_data/rag_tsvc_84.json"
    with open(rag_query_path) as f:
        datas = json.load(f)

    df_id = pd.read_csv(f"./experiment_results/tsvc/time_tsvc_{config['date']}.csv", index_col=0)

    times = {}
    for i, data in enumerate(datas):
        filename = data["filename"]
        print(i, filename)

        
        row_file = df_id[df_id["filename"] == filename]
        # print(row_file)
        if row_file[f"time_{config['suffix']}"].iloc[0] == np.inf:
            times[filename] = [float("inf")]
            continue

        id = row_file[f"id_{config['suffix']}"].iloc[0]
        
        file_path = os.path.join(opt_dir, f"{filename}_{id}.{config['suffix']}.c")
        output_path = os.path.join(opt_dir, f"{filename}_{id}.{config['suffix']}.{config['compiler_suffix']}.out")
        
        if (compile_result := tsvc_compile(
            file_path=file_path,
            tsvc_header_path=ori_dir,
            output_path=output_path,
            compiler=config["compiler"],
        )):
            print(f"compile fail on {filename}: {compile_result}")
            data["ori_sum"], times[filename] = False, [float("inf")]
            continue
        
        _, data["ori_sum"], times[filename] = tsvc_execute(
            exec_path=output_path,
            mode="time",
            timeout=600,
        )
        
    with open(f"./experiment_results/tsvc/tsvc_{config['suffix']}_{today}.{config['compiler_suffix']}.json", "w") as f:
        json.dump(times, f)

def process_lore(config):
    """处理 lore 数据集"""
    ori_dir = "./data/raw_data/benchmark/LORE_artificial"
    opt_dir = "./experiment_results/lore/opt_files"
    rag_query_path = "./data/raw_data/rag_lore_49.json"
    with open(rag_query_path) as f:
        datas = json.load(f)

    df_id = pd.read_csv(f"./experiment_results/lore/time_lore_{config['date']}.csv", index_col=0)

    times = {}
    for i, data in enumerate(datas):
        filename = data["filename"]
        print(i, filename)

        row_file = df_id[df_id["filename"] == os.path.basename(filename)]
        # print(row_file)
        if row_file[f"time_{config['suffix']}"].iloc[0] == np.inf:
            times[filename] = [float("inf")]
            continue

        id = row_file[f"id_{config['suffix']}"].iloc[0]
        
        file_path = os.path.join(opt_dir, f"{filename}_{id}.{config['suffix']}.c")
        output_path = os.path.join(opt_dir, f"{filename}_{id}.{config['suffix']}.{config['compiler_suffix']}.out")
        
        if (compile_result := lore_compile(
            file_path=file_path,
            lore_header_path=ori_dir,
            output_path=output_path,
            compiler=config["compiler"],
        )):
            print(f"compile fail on {filename}: {compile_result}")
            data["ori_sum"], times[filename] = False, [float("inf")]
            continue

        _, data["ori_sum"], times[filename] = lore_execute(
            exec_path=output_path,
            mode="time",
            timeout=600,
        )

    with open(f"./experiment_results/lore/lore_{config['suffix']}_{today}.{config['compiler_suffix']}.json", "w") as f:
        json.dump(times, f)
        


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
        default="clang-20", 
        choices=["clang-20", "icx", "gcc-15"], 
        help="选择使用的编译器", 
    )
    argparser.add_argument(
        "-s", "--suffix", 
        type=str, 
        default="10220", 
        help="选择优化代码后缀", 
    )
    argparser.add_argument(
        "-d", "--date", 
        type=str, 
        default="250812", 
        choices=["250812"], 
        help="选择优化代码的时间戳", 
    )
    args = argparser.parse_args()

    # 配置后缀
    if "graphite" in args.compiler:
        compiler_suffix = "gcc-15_graphite"
    elif "polly" in args.compiler:
        compiler_suffix = "clang-20_polly"
    else:
        compiler_suffix = args.compiler

    config = {
        "compiler": args.compiler, 
        "compiler_suffix": compiler_suffix, 
        "suffix": args.suffix, 
        "date": args.date, 
    }

    # 使用显式函数调用代替动态调用
    processors = {
        "polybench": process_polybench,
        "lore": process_lore,
        "tsvc": process_tsvc
    }
    
    processors[args.benchmark](config)
