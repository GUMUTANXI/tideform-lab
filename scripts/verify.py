"""One offline acceptance run. No service keys or persistent test records."""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITES = [
    ("studio", "tests"),
    ("forge", "forge"),
    ("harbor", "harbor"),
    ("festival", "designkit"),
    ("film", "story"),
]


def launch(*args):
    subprocess.run([sys.executable, "-B", *args], cwd=ROOT, check=True)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--stage", choices=("M1", "M2", "M3", "M4", "all"), default="all")
    opt = cli.parse_args()
    wanted = {
        "M1": {"studio", "forge"},
        "M2": {"studio", "forge"},
        "M3": {"studio", "harbor"},
        "M4": {"festival", "film", "studio"},
        "all": {k for k, _ in SUITES},
    }[opt.stage]
    for topic, folder in SUITES:
        if topic not in wanted:
            continue
        print("Checking", topic, flush=True)
        launch("-m", "unittest", "discover", "-s", folder, "-p", "test_*.py")
    if opt.stage in ("all", "M1"):
        launch("-m", "studio.train")
    if "forge" in wanted:
        launch("-m", "forge.verify")
        launch("-m", "scripts.concepts")
    if "harbor" in wanted:
        launch("-m", "harbor")
    if "festival" in wanted:
        launch("-m", "designkit")
    if "film" in wanted:
        launch("story/render.py", "check")
        launch("story/render.py", "qc")
    print("PASS", opt.stage, "· local synthetic checks")


if __name__ == "__main__":
    main()
