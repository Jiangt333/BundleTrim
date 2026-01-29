# app.py
import numpy as np

def handler(event, context):
    data = [10, 20, 30, 40, 50]
    result = np.mean(data)
    return {
        'statusCode': 200,
        'body': f"The average is {result}"
    }