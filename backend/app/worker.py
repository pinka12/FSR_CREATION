import os
import sys

# Ensure repo root is on sys.path so `src` can be imported
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.append(REPO_ROOT)

from app.celery_app import celery_app
from app import tasks  # noqa: F401

if __name__ == "__main__":
    celery_app.start()
