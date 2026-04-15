"""CLI helper to execute the review graph with sample payloads."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from uuid import NAMESPACE_DNS, uuid5

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.dependencies import get_ai_service
from schemas.enums import ReviewMode
from schemas.request import ReviewRequest


SAMPLE_DIFF = """diff --git a/app.py b/app.py
@@ -1,3 +1,7 @@
+import logging
+
 def handler(event, context):
     return {"status": "ok"}
"""


def main():
    parser = argparse.ArgumentParser(description="Run LangGraph sample")
    parser.add_argument("--task", default="demo")
    parser.add_argument("--mode", default="SYNC", choices=[mode.value for mode in ReviewMode])
    args = parser.parse_args()

    request = ReviewRequest(
        taskId=uuid5(NAMESPACE_DNS, args.task),
        projectId="demo",
        repo="git@example/demo.git",
        branch="main",
        files=[{"path": "app.py", "diff": SAMPLE_DIFF}],
        mode=ReviewMode(args.mode),
    )
    ai_service = get_ai_service()
    result = ai_service.run_sync(request)
    print(json.dumps(result.model_dump(by_alias=True), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
