import os
import json

def trim_dependencies(project_root, keep_list_file, output_log_file="deleted_files_log.json", dry_run=False):
    # 1. 读取白名单
    if not os.path.exists(keep_list_file):
        print(f"[!] 错误：找不到白名单文件 {keep_list_file}")
        return

    with open(keep_list_file, 'r') as f:
        keep_files = set(line.strip() for line in f)
    
    print(f"[*] 白名单包含 {len(keep_files)} 个文件")

    # 2. 初始化记录列表
    deleted_files_record = []
    
    delete_count = 0
    reclaimed_size = 0
    
    for root, dirs, files in os.walk(project_root):
        if "__pycache__" in root or ".git" in root:
            continue
            
        for file in files:
            full_path = os.path.abspath(os.path.join(root, file))
            
            # 只处理 Python 相关文件
            if not (file.endswith('.py') or file.endswith('.so') or file.endswith('.pyc')):
                continue
            
            # 核心判断：不在白名单 且 不是入口文件
            if full_path not in keep_files and "lambda.py" not in full_path:
                file_size = os.path.getsize(full_path)
                
                # 记录到列表
                deleted_files_record.append({
                    "path": full_path,
                    "size_bytes": file_size,
                    "status": "would_delete" if dry_run else "deleted"
                })

                if dry_run:
                    print(f"[预演删除] {full_path}")
                else:
                    try:
                        os.remove(full_path)
                        print(f"[已删除] {full_path}")
                    except Exception as e:
                        print(f"[删除失败] {full_path}: {e}")
                
                delete_count += 1
                reclaimed_size += file_size

    # 3. 导出删除记录到 JSON
    with open(output_log_file, "w", encoding="utf-8") as f:
        json.dump(deleted_files_record, f, indent=4, ensure_ascii=False)

    print("-" * 30)
    print(f"统计：{'拟' if dry_run else '已'}删除 {delete_count} 个文件")
    print(f"节省空间：{reclaimed_size / 1024 / 1024:.2f} MB")
    print(f"删除详情已导出至: {os.path.abspath(output_log_file)}")
    
    if dry_run:
        print("[提示] 当前为 Dry Run 模式，请将代码中 dry_run=False 以执行物理删除。")

if __name__ == "__main__":
    PROJECT_ROOT = "/home/jiangt/Agent-FaaS/test/app3" 
    KEEP_LIST = "dynamic_file_list.txt"
    LOG_FILE = "deleted_files.json" # 导出结果的文件名
    
    # 第一次建议开启 Dry Run
    trim_dependencies(PROJECT_ROOT, KEEP_LIST, LOG_FILE, dry_run=False)