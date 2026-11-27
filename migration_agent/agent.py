"""The migration loop: rewrite one file -> run its tests -> feed failures back -> retry."""
import ast
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from .llm import chat, extract_code
from .prompts import SYSTEM_PROMPT, retry_prompt, user_prompt
from .tools import find_source_files, imported_modules, order_by_dependencies, run_tests


@dataclass
class FileResult:
    path: str
    status: str  # "migrated", "failed", or "skipped"
    attempts: int
    seconds: float
    note: str = ""


def _test_target(project: Path, rel: Path):
    """Use the matching test file if there is one (tests/test_<name>.py), else the full suite."""
    candidate = Path("tests") / f"test_{rel.stem}.py"
    return str(candidate) if (project / candidate).exists() else None


def migrate_file(project: Path, rel: Path, model: str, max_retries: int) -> FileResult:
    path = project / rel
    original = path.read_text(encoding="utf-8")
    target = _test_target(project, rel)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt(str(rel), original)},
    ]
    start = time.perf_counter()
    last_feedback = ""

    for attempt in range(1, max_retries + 1):
        reply = chat(model, messages)
        code = extract_code(reply)

        try:
            ast.parse(code)
        except SyntaxError as exc:
            last_feedback = f"SyntaxError: {exc.msg} (line {exc.lineno})"
        else:
            path.write_text(code, encoding="utf-8")
            passed, output = run_tests(project, target)
            if passed:
                return FileResult(str(rel), "migrated", attempt, time.perf_counter() - start)
            last_feedback = output

        print(f"    attempt {attempt} failed")
        messages.append({"role": "assistant", "content": reply})
        messages.append({"role": "user", "content": retry_prompt(last_feedback)})

    path.write_text(original, encoding="utf-8")  # rollback so we never leave broken code behind
    return FileResult(str(rel), "failed", max_retries, time.perf_counter() - start,
                      note=last_feedback.strip().splitlines()[-1] if last_feedback.strip() else "")


def migrate_project(src: Path, out: Path, model: str, max_retries: int = 3) -> list:
    shutil.copytree(src, out, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".git"))

    print("Baseline test run (expected to fail before migration)...")
    passed, _ = run_tests(out)
    print(f"  baseline: {'PASS' if passed else 'FAIL'}\n")

    files = order_by_dependencies(out, find_source_files(out))
    print("Migration order:", ", ".join(str(f) for f in files), "\n")

    results, failed = [], set()
    for rel in files:
        print(f"Migrating {rel} ...")
        # skip files whose dependencies failed, since their tests can't pass anyway
        deps_failed = {m for m in imported_modules(out / rel) if m in failed}
        if deps_failed:
            print(f"  skipped (depends on failed: {', '.join(sorted(deps_failed))})")
            results.append(FileResult(str(rel), "skipped", 0, 0.0, note="dependency failed"))
            failed.add(rel.stem)
            continue
        result = migrate_file(out, rel, model, max_retries)
        if result.status == "failed":
            failed.add(rel.stem)
        results.append(result)
        print(f"  -> {result.status} after {result.attempts} attempt(s), {result.seconds:.1f}s")

    print("\nFinal full test run...")
    final_ok, final_output = run_tests(out)
    write_report(out, model, results, final_ok, final_output)
    print(f"  final: {'PASS' if final_ok else 'FAIL'}")
    return results


def write_report(out: Path, model: str, results: list, final_ok: bool, final_output: str):
    lines = [
        "# Migration Report", "",
        f"- Model: `{model}`",
        f"- Final test suite: **{'PASS' if final_ok else 'FAIL'}**", "",
        "| File | Status | Attempts | Time (s) | Note |",
        "|------|--------|----------|----------|------|",
    ]
    for r in results:
        lines.append(f"| {r.path} | {r.status} | {r.attempts} | {r.seconds:.1f} | {r.note} |")
    if not final_ok:
        lines += ["", "## Final test output", "", "```", final_output, "```"]
    (out / "MIGRATION_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
