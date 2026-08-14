import json, argparse, datetime
import pandas as pd
import numpy as np
import os

def cal_mean(v):
    # Convert list to numpy array for easier operations
    v_arr = np.array(v, dtype=np.float64)
    
    # Replace 0 with inf
    v_arr[v_arr == 0] = np.inf
    
    # Check for mixed infinity and finite values
    has_inf = np.isinf(v_arr).any()
    all_inf = np.isinf(v_arr).all()
    
    if has_inf and not all_inf:
        print(f"Mixed infinite and finite values found in {v_arr}")
        v_arr = np.ma.masked_invalid(v_arr)  # 屏蔽无效值（inf和nan）
    
    # Calculate mean (will be inf if all values are inf)
    return np.mean(v_arr)

def min_time_extract(args, suffix):
    
    data = []
    
    # dirname = os.path.dirname(names[suffix])
    # basename = os.path.basename(names[suffix])
    
    # # 在文件名前添加前缀
    # new_basename = "new_" + basename
    
    # # 组合成新路径
    # new_path = os.path.join(dirname, new_basename)
    
    with open(f"experiment_results/{args.benchmark}/logs/suffix_to_result_lists.json", "r") as f:
        names = json.load(f)
    
    results_path = f"./experiment_results/{args.benchmark}/logs/{names[suffix][-1]}/result_{suffix}_{names[suffix][-1]}.jsonl"
    
    with open(results_path, "r") as f:
        for line in f:
            entry = json.loads(line)

            filename = os.path.basename(entry["benchmark_basename"])
            
            # Process exec_time_all, ignoring "original" and "final"
            time_data = {}
            for k, v in entry["exec_time_all"].items():
                if k == "original":
                    continue
                
                # print(f"{filename}_{suffix}:")
                time_data[k] = cal_mean(v)

            # 检查0-5和final是否全为inf
            all_candidates_inf = all(np.isinf(time_data.get(k, 0)) for k in time_data)

            if all_candidates_inf:
                # 如果所有候选值都是inf，则min_time固定为inf
                min_id = "inf"
                min_time = np.inf
            else:
                # 正常排序（包含final）
                sorted_time_data = sorted(time_data.items(), key=lambda x: (x[1], x[0]))
                min_id, min_time = sorted_time_data[0]

            data.append({
                "filename": filename,
                f"id_{suffix}": min_id,
                f"time_{suffix}": min_time
            })

    return pd.DataFrame(data)

def time_extract(file_path, suffix):
    if os.path.isfile(file_path):
        with open(file_path, 'r') as f:
            time = json.load(f)
        df = pd.DataFrame({
            "filename": time.keys(),  # 提取所有 key 作为 filename
            f"time_{suffix}": time.values(),   # 提取所有 value（列表）作为 time
        })
        df["filename"] = df["filename"].apply(lambda x: x.split("/")[-1])
        df[f"time_{suffix}"] = df[f"time_{suffix}"].apply(lambda x: cal_mean(x))
    else:
        df = pd.DataFrame([], columns = ["filename", f"time_{suffix}"])
    return df

if __name__ == "__main__":
    
    today = datetime.datetime.now().strftime('%y%m%d')
    
    argparser = argparse.ArgumentParser()
    argparser.add_argument("-b", "--benchmark", type=str, default="polybench", choices=["polybench", "lore", "tsvc"])
    args = argparser.parse_args()
    
    # ori_gcc
    ori_time_path = f"experiment_results/{args.benchmark}/{args.benchmark}_ori_time.gcc-15.json"
    df_ori = time_extract(ori_time_path, "ori")

    # pluto_gcc
    pluto_time_path = f"./experiment_results/{args.benchmark}/{args.benchmark}_pluto_time.gcc-15.json"
    df_pluto = time_extract(pluto_time_path, "pluto")
    
    df = pd.merge(df_ori, df_pluto)
    
    # ori_clang
    clang_time_path = f"./experiment_results/{args.benchmark}/{args.benchmark}_ori_time.clang-20.json"
    df_clang = time_extract(clang_time_path, "ori_clang-20")
    
    df = pd.merge(df, df_clang)
    
    # ori_icx
    icx_time_path = f"./experiment_results/{args.benchmark}/{args.benchmark}_ori_time.icx.json"
    df_icx = time_extract(icx_time_path, "ori_icx")
    
    df = pd.merge(df, df_icx)
    
    # suffix = f"{int(self.args.use_rag)}"
    # rerank_suffix_map = {
    #     "serial": "0",
    #     "hybrid": "1",
    # }
    # suffix += rerank_suffix_map.get(self.args.reranking, "0")
    
    # score_suffix_map = {
    #     "bm25": "0",
    #     "LAScore": "1",
    #     "weight": "2",
    # }
    # suffix += score_suffix_map.get(self.args.scoring, "0")
    
    # llm_suffix_map = {
    #     "gpt-4o": "0",
    #     "deepseek-r1": "1",
    #     "deepseek-v3": "2",
    # }
    # suffix += llm_suffix_map.get(self.args.llm, "0")
    
    # index_suffix_map = {
    #     "looprag": "0",
    #     "colagen": "1",
    # }
    
    options = ["10120", "00020", "10020", "10220", "10121",
               "10100", "00000", "10000", "10200", "10101",]
    
    for option in options:
        df = pd.merge(df, min_time_extract(args, option))
    
    results_path = f"./experiment_results/{args.benchmark}/time_{args.benchmark}_{today}.csv"
    print(f"stored in {results_path}")
    df.to_csv(results_path)
    
    
