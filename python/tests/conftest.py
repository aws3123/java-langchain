import os
import sys
from pathlib import Path

os.environ.setdefault("PERSISTENCE_BACKEND", "inmemory")
os.environ.setdefault("VECTOR_BACKEND", "stub")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
