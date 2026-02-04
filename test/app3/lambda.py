# import sys
# import os
import logging

# # 1. 获取当前脚本所在的绝对路径
# current_dir = os.path.dirname(os.path.abspath(__file__))
# # 2. 拼接出存放 numpy 的那个目录 (test/app3)
# # 注意：这里是指向 numpy 父级目录，不是 numpy 目录本身
# custom_lib_path = os.path.join(current_dir)
# # 3. 将这个路径插入到 sys.path 的第 0 个位置 (优先级最高)
# if custom_lib_path not in sys.path:
#     sys.path.insert(0, custom_lib_path)

# print(f"[*] 已添加自定义库路径: {custom_lib_path}")

import numpy as np

logger = logging.getLogger()
logger.setLevel(logging.INFO)
logger.info('Loading function')

def handler(event, context):
    lib_version = {'numpy': np.__version__}
    print(f"[*] Numpy source: {np.__file__}") 
    print("Numpy version:", lib_version)
    logger.info(lib_version)
    return lib_version

if __name__ == "__main__":
    handler(None, None)