import logging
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