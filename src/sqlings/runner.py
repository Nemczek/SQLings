"""Run each attempt in a disposable worker, bounded by wall-clock time."""

import json
import subprocess
import sys

TIMEOUT_SECONDS = 10


def run(exercise_id: str, query: str) -> dict:
    with subprocess.Popen(
        [sys.executable, "-m", "sqlings.worker"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    ) as process:
        try:
            stdout, stderr = process.communicate(
                json.dumps({"exercise_id": exercise_id, "query": query}),
                timeout=TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            return {"status": "fail", "message": "Query exceeded the 10-second limit."}
        except BaseException:
            process.kill()
            process.communicate()
            raise
    if process.returncode:
        return {
            "status": "error",
            "message": f"Worker exited unexpectedly: {stderr[:1000]}",
        }
    try:
        return json.loads(stdout)
    except json.JSONDecodeError:
        return {"status": "error", "message": "Worker returned an invalid response."}
