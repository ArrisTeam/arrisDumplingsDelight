"""运行包体检查和隔离的 Python 2.7 联装测试。"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def interpreter():
    if os.getenv("FD_PY2"):
        return [os.environ["FD_PY2"]]
    candidates = (["python2.7"], ["python2"], ["py", "-2.7"], ["python"])
    for cmd in candidates:
        if shutil.which(cmd[0]) and subprocess.run(cmd + [
            "-c", "import sys; sys.exit(sys.version_info[:2] != (2, 7))"
        ], stderr=subprocess.DEVNULL).returncode == 0:
            return cmd
    raise SystemExit("请设置 FD_PY2 指向 Python 2.7 可执行文件")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--static", action="store_true", help="仅检查包体")
    parser.add_argument("filter", nargs="?", default="", help="按测试名称过滤")
    args = parser.parse_args()
    subprocess.check_call([sys.executable, "tools/release.py", "--dry-run"], cwd=ROOT)
    if args.static:
        return
    config = json.loads((ROOT / "release.json").read_text(encoding="utf-8"))
    tests = [case for case in config["tests"] if args.filter in " ".join(case)]
    if not tests:
        raise SystemExit("没有匹配的测试")
    py2 = interpreter()
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    for case in tests:
        print("==", *case, flush=True)
        subprocess.check_call(py2 + ["-B"] + case, cwd=ROOT, env=env)


if __name__ == "__main__":
    main()
