import subprocess
import datetime
import sys
import time

def run_command(command, log_file):
    """Execute a command and log its output to both console and file."""
    print(f"\nExecuting command: {command}\n")
    log_file.write(f"\nCommand: {command}\n")
    log_file.flush()
    
    process = subprocess.Popen(
        command,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )
    
    for line in process.stdout:
        sys.stdout.write(line)
        log_file.write(line)
        log_file.flush()
    
    return process.wait()

def main():
    # Define the commands to run
    benchmark = "polybench"
    base_command = ["python3", "main.py", "-b", benchmark]
    commands = []
    for llm in ["gpt-4o", "deepseek-v3"]:
        for rag in ["--use_rag", ""]:
            if rag == "--use_rag":
                for scoring in ["weight", "aware", "bm25"]:
                    if scoring == "weight":
                        for index in ["polycoder", "colagen"]:
                            command = base_command + ["--llm", llm, rag, "--rerag", "-s", scoring, "-i", index]
                            commands.append(command)
                    else:
                        command = base_command + ["--llm", llm, rag, "--rerag", "-s", scoring]
                        commands.append(command)
            else:
                command = base_command + ["--llm", llm]
                commands.append(command)
    cmds = commands
    
    
    
    # commands_past = [
    #     ["python3", "main.py", "-b", "lore", "--llm", "deepseek-v3", "--use_rag", "-s", "weight", "--rerag", "-i", "polycoder"],
    #     ["python3", "main.py", "-b", "lore", "--llm", "deepseek-v3"],
    #     ["python3", "main.py", "--use_rag", "-s", "weight", "--rerag", "-b", "lore", "--llm", "gpt-4o", "-i", "polycoder"],
    #     ["python3", "main.py", "-b", "lore", "--llm", "gpt-4o"],
    # ]
    commands_past = [
        ["python3", "main.py", "-b", "lore", "--llm", "deepseek-v3", "--use_rag", "-s", "weight", "--rerag", "-i", "polycoder"],
    ]
    # cmds = commands_past
    
    # commands_new = []
    # for sublist in commands:
    #     # 将子列表转换为frozenset（不可变集合，可哈希）
    #     sub_set = frozenset(sublist)
    #     # 检查是否存在于list_b中任意一个元素的集合形式
    #     if not any(frozenset(item) == sub_set for item in commands_past):
    #         commands_new.append(sublist)
    # cmds = commands_new
    
    
    
    # for i, c in enumerate(cmds):
    #     print(i, " ".join(c))
    # return
    
    
    
    # Create a timestamped log file
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_filename = f"wavefront_main_{timestamp}.log"
    
    with open(log_filename, 'w') as log_file:
        log_file.write(f"Execution started at: {datetime.datetime.now()}\n")
        
        # Run each command
        for i, cmd in enumerate(cmds, 1):
            log_file.write(f"\n=== Starting command {i} of {len(cmds)} ===\n")
            return_code = run_command(" ".join(cmd), log_file)
            log_file.write(f"\n=== Command {i} completed with return code: ===\n {return_code}\n")
            time.sleep(60)
        
        log_file.write(f"\nExecution completed at: {datetime.datetime.now()}\n")
    
    print(f"\nAll commands executed. Output logged to {log_filename}")

if __name__ == "__main__":
    main()