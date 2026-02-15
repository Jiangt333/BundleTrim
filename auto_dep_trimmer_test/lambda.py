import time
init_st = time.time() * 1000

import logging
import numpy as np


IS_COLD_START = True 

logger = logging.getLogger()
logger.setLevel(logging.INFO)
logger.info('Loading function')

init_ed = time.time() * 1000

def handler(event, context):
    global IS_COLD_START  
    fun_st = time.time() * 1000
    start_type = "Cold Start" if IS_COLD_START else "Warm Start"
    print(f'Execution Type: {start_type}')
    
    try:
        lib_version = {'numpy': getattr(np, '__version__', 'Attribute missing')}
    except Exception as e:
        lib_version = {'error': str(e)}
    
    logger.info(lib_version)
    
    fun_ed = time.time() * 1000

    init_interval = init_ed - init_st
    fun_interval = fun_ed - fun_st

    result = {
        "StartType": start_type,
        "InitInterval_ms": init_interval,
        "FunctionInterval_ms": fun_interval,
        "TotalInterval_ms": (fun_ed - init_st) if IS_COLD_START else fun_interval
    }
    
    logger.info(f"Performance Metrics: {result}")
    
    IS_COLD_START = False 

    return (
        'StartType:{},'.format(start_type) +
        'InitInterval:{:.2f}ms,'.format(init_interval) + 
        'functionInterval:{:.2f}ms,'.format(fun_interval) +
        'numpy_version:{}'.format(lib_version.get('numpy', 'Error'))
    )

if __name__ == "__main__":
    handler({}, None)