import os
import json
import shutil

def trim_dependencies(target_dir, keep_list_file, dry_run=True):
    # 1. 读取白名单
    if not os.path.exists(keep_list_file):
        print("错误: 找不到白名单文件")
        return

    keep_suffixes = set()
    with open(keep_list_file, 'r') as f:
        for line in f:
            path = line.strip()
            # 提取文件名
            keep_suffixes.add(os.path.basename(path))
            # 提取 site-packages 或 dist 后的相对路径
            if "dist/" in path:
                keep_suffixes.add(path.split("dist/")[-1])

    print(f"[*] 已加载白名单规则")

    delete_count = 0
    reclaimed_size = 0
    
    # 2. 遍历目录
    for root, dirs, files in os.walk(target_dir):
        # 跳过干扰目录
        if "__pycache__" in root or ".dist-info" in root:
            continue
            
        for file in files:
            full_path = os.path.abspath(os.path.join(root, file))
            
            # 只处理相关文件，忽略其他数据文件
            if not (file.endswith('.py') or file.endswith('.so') or file.endswith('.pyc')):
                continue

            # --- 核心判断逻辑 (免死金牌) ---
            should_keep = False
            
            # 规则1: 入口文件
            if file == "lambda.py": should_keep = True
            
            # 规则2: 包结构文件 (删了必定报错)
            elif file == "__init__.py": should_keep = True
            
            # 规则3: 动态链接库 (Python Tracer 抓不到的底层依赖)
            # numpy 的 libopenblas 通常在 .libs 文件夹里
            elif file.endswith(".so") or ".libs" in full_path: should_keep = True
            
            # 规则4: 白名单匹配
            else:
                # 相对路径匹配
                for suffix in keep_suffixes:
                    if full_path.endswith(suffix):
                        should_keep = True
                        break
                # 文件名兜底匹配
                if not should_keep and file in keep_suffixes:
                    should_keep = True

            # --- 执行删除 ---
            if not should_keep:
                file_size = os.path.getsize(full_path)
                if dry_run:
                    print(f"[预演] 将删除: {file}")
                else:
                    try:
                        os.remove(full_path)
                    except Exception as e:
                        print(f"删除失败: {e}")
                
                delete_count += 1
                reclaimed_size += file_size

    print("-" * 30)
    mode = "预演模式 (Dry Run)" if dry_run else "实战模式 (Real Run)"
    print(f"[{mode}] 统计: 删除了 {delete_count} 个文件")
    print(f"节省空间: {reclaimed_size / 1024 / 1024:.2f} MB")

if __name__ == "__main__":
    TARGET_DIR = "/home/jiangt/Agent-FaaS/test/app3"
    KEEP_FILE = "dynamic_file_list.txt"
    
    # 【重要】先 True 看看，确认没问题改 False
    trim_dependencies(TARGET_DIR, KEEP_FILE, dry_run=False)