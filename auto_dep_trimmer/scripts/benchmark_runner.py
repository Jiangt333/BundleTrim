import os
import sys
import subprocess
import argparse

def main():
    parser = argparse.ArgumentParser(description="Run trimmer on all lambda benchmarks")
    parser.add_argument("--benchmark-dir", required=True, help="Directory containing lambda folders")
    args = parser.parse_args()
    
    benchmark_dir = os.path.abspath(args.benchmark_dir)
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    trimmer_script = os.path.join(repo_root, "main.py")
    
    if not os.path.isdir(benchmark_dir):
        print(f"Error: {benchmark_dir} is not a directory.")
        sys.exit(1)
        
    for item in os.listdir(benchmark_dir):
        lambda_dir = os.path.join(benchmark_dir, item)
        if not os.path.isdir(lambda_dir):
            continue
            
        req_file = os.path.join(lambda_dir, "requirements.txt")
        if not os.path.exists(req_file):
            print(f"Skipping {item}: No requirements.txt found.")
            continue
            
        print(f"==================================================")
        print(f"Processing Lambda: {item}")
        print(f"==================================================")
        
        # 1. Clean previous dependencies (except code files)
        # Note: We'll install via pip to a fresh temporary folder, or directly to lambda_dir.
        # It's safer to just run pip install into lambda_dir so the trimmer can find it.
        print("Installing dependencies...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", req_file, "-t", lambda_dir],
            check=False
        )
        
        # 2. Run Main Trimmer
        print("Running Auto Trimmer...")
        ret = subprocess.run(
            [sys.executable, trimmer_script, "--target-dir", lambda_dir],
        )
        if ret.returncode == 0:
            print(f"Successfully trimmed {item}")
        else:
            print(f"Failed to trim {item}")

if __name__ == "__main__":
    main()
