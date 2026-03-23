import subprocess
import datetime
import sys
import time
from itertools import product

def run_command(command, log_file):
    """Execute a command and log its output to both console and file."""
    print(f"\n\033[1;34m=== 开始执行: {command} ===\033[0m")
    log_file.write(f"\nCommand: {command}\n")
    log_file.flush()
    
    process = subprocess.Popen(
        command,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        universal_newlines=True
    )
    
    for line in process.stdout:
        sys.stdout.write(line)
        log_file.write(line)
        log_file.flush()
    
    return_code = process.wait()
    
    if return_code != 0:
        print("\033[1;31m=== 执行出错 ===\033[0m")
    else:
        print("\033[1;32m=== 执行成功 ===\033[0m")
    
    return return_code

def main():
    compilers = ["icx", "polly"]
    datasets = ["polybench", "tsvc", "lore"]
    
    # 创建带时间戳的日志文件
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_filename = f"count_oritime_{timestamp}.log"
    
    with open(log_filename, 'w', encoding='utf-8') as log_file:
        log_file.write(f"执行开始于: {datetime.datetime.now()}\n")
        
        # 遍历所有组合
        for i, (compiler, dataset) in enumerate(product(compilers, datasets), 1):
            cmd = f"python3 count_oritime_and_checksum.py -c {compiler} -b {dataset}"
            
            log_file.write(f"\n=== 开始执行第 {i} 个命令 (共 {len(compilers)*len(datasets)} 个) ===\n")
            return_code = run_command(cmd, log_file)
            log_file.write(f"\n=== 命令完成，返回码: {return_code} ===\n")
            
            # 命令之间暂停1分钟
            time.sleep(60)
        
        log_file.write(f"\n执行完成于: {datetime.datetime.now()}\n")
    
    print(f"\n\033[1;32m所有任务完成. 输出已记录到 {log_filename}\033[0m")

if __name__ == "__main__":
    main()