import os
import re
import subprocess as sp
import json
import pandas as pd
import numpy as np
import argparse

argparser = argparse.ArgumentParser()

argparser.add_argument("-c", "--compiler", type=str, default="gcc", choices=["gcc", "clang", "icx", "gcc-15", "graphite", "polly"])
argparser.add_argument("-s", "--suffix", type=str, default="11100", choices=["00000", "10100", "11101", "11000", "11100", "11110", "00010", "10110", "11111", "11010"])

args = argparser.parse_args()

if args.compiler == 'gcc':
    compiler_cmd = ['gcc', '-fopenmp', '-O3']
    output_suffix = 'gcc'
elif args.compiler == 'clang':
    compiler_cmd = ['clang', '-fopenmp', '-O3']
    output_suffix = 'clang-20'
elif args.compiler == 'polly':
    compiler_cmd = ['clang', '-fopenmp', '-O3', '-mllvm', '-polly', '-mllvm', '-polly-parallel', '-mllvm', '-polly-tiling']
    output_suffix = 'clang_polly'
elif args.compiler == 'icx':
    compiler_cmd = ['icx', '-qopenmp', '-O3', '-xHost']
    output_suffix = 'icx'
elif args.compiler == 'gcc-15':
    compiler_cmd = ['gcc-15', '-fopenmp', '-O3']
    output_suffix = 'gcc-15'
elif args.compiler == 'graphite':
    compiler_cmd = ['gcc-15', '-fopenmp', '-O3', '-floop-nest-optimize', '-floop-parallelize-all']
    output_suffix = 'gcc-15_graphite'

# result = sp.run([args.compiler, '--version'], capture_output=True, text=True, check=True)
# print(result.stdout.splitlines()[0])

with open("./utilities/benchmark_list", 'r') as f:
    files = f.read().split()

df_id = pd.read_csv("../../compare_results/time_polybench_1203.csv", index_col=0)

contents = []
errors = []

for file in files:
    print(file[:-2])
    row_file = df_id[df_id["filename"] == os.path.basename(file)[:-2]]
    # print(row_file)
    if row_file[f"time_{args.suffix}"].iloc[0] == np.inf:
        contents.append({'code': file, 'time': np.inf})
        continue

    id = row_file[f"id_{args.suffix}"].iloc[0]
    
    output_path = f'{file[:-2]}_{id}.{args.suffix}.{output_suffix}.out'
    
    header_path = '/'.join(file.split('/')[1:-1])
    
    compile_cmd = compiler_cmd + ['-I', 'utilities', '-I', header_path, 'utilities/polybench.c', f'{file[:-2]}_{id}.{args.suffix}.c', '-DPOLYBENCH_TIME', '-DPOLYBENCH_CHECKSUM_ARRAYS', "-DEXTRALARGE_DATASET", '-lm', '-o', output_path]
    
    compile_output = sp.run(compile_cmd, capture_output=True, text=True)
    
    if compile_output.returncode:
        # print('compile: ', file)
        print(" ".join(compile_cmd))
        errors.append(f'compile error:{file}\n')
    else:
    
        exec_cmd = [output_path]
        
        exec_output = sp.run(exec_cmd, capture_output=True, text=True)
        
        content = []
        
        if exec_output.returncode:
            # print('exec: ', file)
            errors.append(f'exec error:{file}\n')
            contents.append({'code': file, 'time': np.inf})
        else:
            sum = re.findall(r'begin dump:(((?!begin dump).)*)\nend   dump', exec_output.stderr, re.DOTALL)
            # contents.append({'code': file, 'time': exec_output.stdout[:-1], 'checksum': [s[0].split() for s in sum]})
            
            content.append(float(exec_output.stdout[:-1]))
            print(content[0])
            for _ in range(1):
                exec_output = sp.run(exec_cmd, capture_output=True, text=True)
                sum = re.findall(r'begin dump:(((?!begin dump).)*)\nend   dump', exec_output.stderr, re.DOTALL)
                content.append(float(exec_output.stdout[:-1]))
            
            contents.append({'code': file, 'time': np.mean(content)})

with open("error.txt", 'w') as f:
    f.writelines(errors)
         
with open(f"../../evaluation_results/polybench_{args.suffix}_{output_suffix}.jsonl", 'w') as f:
    for l in contents:
        f.write(json.dumps(l) + '\n')
        
# 607970