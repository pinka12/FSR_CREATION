import os
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

MAX_WORKERS = int(os.getenv("JOB_WORKERS", "8"))
_executor = ThreadPoolExecutor(max_workers=MAX_WORKERS)


def submit_job(fn: Callable, *args, **kwargs):
    return _executor.submit(fn, *args, **kwargs)