# count original checksum and execution time of datasets

```
$ python count_oritime_and_checksum.py --dataset polybench 
```

# count execution time of pluto_optimized versions of datasets

```
$ python count_plutotime.py  --dataset polybench 
```

# generate codes with retrieval or without retrieval

```
$ python main.py
$ python main.py --use_rag --use_weight
$ python main.py --use_rag --use_weight --rerag
$ python main.py --use_rag --use_weight --rerag --llm deepseek-v3
$ python main.py --use_rag --use_weight --rerag --llm deepseek-v3 --dataset tsvc
```

# collect results

```
$ python collect_results.py --dataset polybench 
```

# Don't forget to fit in your api-key in llm_response.py!


# 启动 screen
screen -S my_python_job
# 在 screen 会话中运行
python3 test.py > output.log 2>&1
# 按 Ctrl+A, D 退出会话（进程仍在运行）
# 重新进入会话
screen -r my_python_job
# 如果需要终止，直接 Ctrl+C 或关闭 screen
screen -X -S my_python_job quit

systemd-run --user --scope -p MemoryMax=128G -p MemorySwapMax=132G python3 main.py --llm deepseek-v3 --use_rag --scoring weight --rerag --benchmark polybench

screen -S LOOPRAG -d -m bash -c "systemd-run --user --scope -p MemoryMax=128G -p MemorySwapMax=132G python3 main.py --use_rag --scoring weight --rerag --llm deepseek-v3 --benchmark polybench > output.log 2>&1"