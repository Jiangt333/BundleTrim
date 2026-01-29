import logging
import numpy as np
logger = logging.getLogger()
logger.setLevel(logging.INFO)
logger.info('Loading function')

def handler(event, context):
    lib_version = {'numpy': np.__version__}
    print("Numpy version:", lib_version)
    logger.info(lib_version)
    return lib_version

# def test():
#     event = {}
#     context = {}
#     result = np.absolute(-42)
#     print("test function output:", result)

# def test1():
#     event = {}
#     context = {}
#     result = handler(event, context)
#     print("test function output:", result)

if __name__ == "__main__":
    handler(None, None)