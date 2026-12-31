import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import publish

if __name__ == "__main__":
    publish(TASK, "release/store.json")
