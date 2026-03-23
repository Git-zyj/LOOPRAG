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
    
    command = "python3 count_oritime_and_checksum.py -c graphite"
    
    commands = []
    for b in ["tsvc"]:
        commands.append(command + " -b " + b)
    
    # Create a timestamped log file
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_filename = f"wavefront_ori_{timestamp}.log"
    
    with open(log_filename, 'w') as log_file:
        log_file.write(f"Execution started at: {datetime.datetime.now()}\n")
        
        # Run each command
        for i, cmd in enumerate(commands, 1):
            log_file.write(f"\n=== Starting command {i} of {len(commands)} ===\n")
            return_code = run_command(cmd, log_file)
            log_file.write(f"\n=== Command {i} completed with return code: ===\n {return_code}\n")
            time.sleep(60)
        
        log_file.write(f"\nExecution completed at: {datetime.datetime.now()}\n")
    
    print(f"\nAll commands executed. Output logged to {log_filename}")

if __name__ == "__main__":
    main()