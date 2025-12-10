# src/utils.py
import time
from itertools import islice

def chunked(iterable, n):
    it = iter(iterable)
    while True:
        x = list(islice(it, n))
        if not x:
            return
        yield x

def safe_execute(request, retries=3, backoff=1.0):
    """
    Execute a googleapiclient request with simple retry/backoff.
    """
    for i in range(retries):
        try:
            return request.execute()
        except Exception as e:
            if i == retries - 1:
                raise
            time.sleep(backoff * (2 ** i))
