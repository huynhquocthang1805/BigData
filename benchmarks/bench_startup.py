"""Cold Compose project, prebuilt images, local Silver. Keep the volumes for inspection."""
import argparse
import json
import subprocess
import time
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4


def probe(port, path):
    try:
        with urlopen(f"http://127.0.0.1:{port}/{path}", timeout=1) as response:
            return response.read()
    except OSError:
        return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="docker-compose.yml")
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()
    if not Path("data/lake/silver/measurements/_SUCCESS").is_file():
        parser.error("Prepare local Silver before measuring startup")
    if probe(18000, "health") or probe(18501, "_stcore/health"):
        parser.error("Benchmark ports in use")
    project = "wqboot-" + uuid4().hex[:8]
    cmd = ["docker", "compose", "--project-directory", ".", "-p", project, "-f", args.base,
           "-f", "docker-compose.single.yml", "-f", "benchmarks/startup.yml"]
    print(project, flush=True)
    start = time.monotonic()
    marks = {}

    def mark(key):
        if key not in marks:
            marks[key] = round(time.monotonic() - start, 2)
            print(key, marks[key], flush=True)

    proc = subprocess.Popen(cmd + ["up", "-d", "--no-build"])
    try:
        while time.monotonic() - start < args.timeout:
            if proc.poll() not in (None, 0):
                raise RuntimeError("Compose failed")
            if "api" not in marks and probe(18000, "health"):
                mark("api")
            if "dashboard" not in marks and probe(18501, "_stcore/health") == b"ok":
                mark("dashboard")
            if "api" in marks:
                if "catalog" not in marks and json.loads(probe(18000, "stations") or b"[]"):
                    mark("catalog")
                result = json.loads(probe(18000, "pipeline/metrics?limit=1") or b"{}")
                if result.get("totals", {}).get("measurements"):
                    mark("observations")
                if result.get("latency") and "dashboard" in marks and proc.poll() == 0:
                    mark("first_completed_batch")
                    print(json.dumps({"project": project, "seconds": marks, "totals": result["totals"]}))
                    return
            time.sleep(.5)
        raise TimeoutError(marks)
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
        subprocess.run(cmd + ["down"], check=True)


if __name__ == "__main__":
    main()
