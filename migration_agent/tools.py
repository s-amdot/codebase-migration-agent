"""Tools the agent can use: find files, order them, run tests."""
import os
import re
import subprocess
import sys
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

SKIP_DIRS = {"tests", "__pycache__", "venv", ".venv", "node_modules"}
SKIP_FILES = {"conftest.py"}


def find_source_files(project: Path) -> list:
    """All .py files that should be migrated (relative paths), excluding tests."""
    files = []
    for path in sorted(project.rglob("*.py")):
        rel = path.relative_to(project)
        if any(part in SKIP_DIRS or part.startswith(".") for part in rel.parts):
            continue
        if rel.name in SKIP_FILES:
            continue
        files.append(rel)
    return files


def imported_modules(path: Path) -> set:
    """Regex-based import scan. We can't use ast here: Python 2 files may not parse."""
    text = path.read_text(encoding="utf-8")
    found = set()
    for m in re.finditer(r"^\s*from\s+([A-Za-z_]\w*)", text, re.MULTILINE):
        found.add(m.group(1))
    for m in re.finditer(r"^\s*import\s+(.+)$", text, re.MULTILINE):
        for part in m.group(1).split(","):
            name = part.strip().split(" as ")[0].split(".")[0].strip()
            if name:
                found.add(name)
    return found


def order_by_dependencies(project: Path, files: list) -> list:
    """Migrate dependencies first, so a file's tests aren't broken by an unmigrated import."""
    by_stem = {f.stem: f for f in files}
    graph = {}
    for f in files:
        mods = imported_modules(project / f)
        graph[f] = {by_stem[m] for m in mods if m in by_stem and by_stem[m] != f}
    try:
        return list(TopologicalSorter(graph).static_order())
    except CycleError:
        return files


def run_tests(project: Path, target: str = None, timeout: int = 120):
    """Run pytest in the project. Returns (passed: bool, output: str)."""
    cmd = [sys.executable, "-m", "pytest", "-x", "-q", "--tb=short", "--no-header",
           "-p", "no:cacheprovider"]
    if target:
        cmd.append(target)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        proc = subprocess.run(cmd, cwd=project, capture_output=True, text=True,
                              timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return False, "Tests timed out."
    output = (proc.stdout + proc.stderr)[-3000:]
    return proc.returncode == 0, output
