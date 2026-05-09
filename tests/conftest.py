import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

collect_ignore = [
    "test_e2e_5chapters.py",
    "test_all_endpoints.py",
]
