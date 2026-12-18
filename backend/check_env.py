"""
check_env.py - exits 0 if everything in requirements.txt is installed
(with the pinned version for '=='), otherwise prints what is missing and exits 1.
Used by start.bat so it only runs pip when something is actually missing.
"""
import re
import sys
from importlib import metadata
from pathlib import Path

ALIASES = {"tensorflow": ["tensorflow", "tensorflow-cpu", "tensorflow-intel"]}


def installed_version(name):
    for cand in ALIASES.get(name.lower(), [name]):
        try:
            return metadata.version(cand)
        except metadata.PackageNotFoundError:
            continue
    return None


def as_tuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


problems = []
for line in (Path(__file__).parent / "requirements.txt").read_text(encoding="utf-8").splitlines():
    line = line.split("#")[0].strip()
    if not line:
        continue
    m = re.match(r"([A-Za-z0-9_.\-]+)(?:\[.*\])?\s*(==|>=)?\s*([\w.]+)?", line)
    name, op, want = m.groups()
    have = installed_version(name)
    if have is None:
        problems.append(f"{name} (not installed)")
    elif op == "==" and have != want:
        problems.append(f"{name} (found {have}, need {want})")
    elif op == ">=" and as_tuple(have) < as_tuple(want):
        problems.append(f"{name} (found {have}, need >= {want})")

if problems:
    print("Missing or wrong packages: " + ", ".join(problems))
    sys.exit(1)
print("All dependencies are installed.")
