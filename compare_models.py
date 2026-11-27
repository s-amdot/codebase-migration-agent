"""Run the migration agent with several Ollama models and write a comparison table.

Example:
    python compare_models.py --models qwen2.5-coder:3b qwen2.5-coder:7b llama3.1:8b --runs 2
"""
import argparse
import shutil
import statistics
from pathlib import Path

from migration_agent.agent import migrate_project
from migration_agent.tools import run_tests


def safe_name(model: str) -> str:
    return model.replace(":", "_").replace("/", "_")


def run_once(model: str, run_no: int, project: Path, root: Path, retries: int) -> dict:
    out = root / f"{safe_name(model)}_run{run_no}"
    if out.exists():
        shutil.rmtree(out)
    results = migrate_project(project, out, model, retries)
    final_ok, _ = run_tests(out)
    return {
        "total": len(results),
        "migrated": sum(r.status == "migrated" for r in results),
        "first_try": sum(r.status == "migrated" and r.attempts == 1 for r in results),
        "attempts": sum(r.attempts for r in results),
        "seconds": sum(r.seconds for r in results),
        "final_ok": final_ok,
        "files": {r.path: (r.status, r.attempts) for r in results},
    }


def build_report(project: Path, runs: int, stats: dict, errors: dict) -> str:
    lines = [
        "# Model Comparison", "",
        f"- Project: `{project}`",
        f"- Runs per model: {runs}", "",
        "| Model | Files migrated | First-try passes | Avg attempts | Avg time (s) | Final suite passed |",
        "|-------|----------------|------------------|--------------|--------------|--------------------|",
    ]
    for model, rs in stats.items():
        total = rs[0]["total"]
        lines.append(
            f"| {model} "
            f"| {statistics.mean(r['migrated'] for r in rs):.1f}/{total} "
            f"| {statistics.mean(r['first_try'] for r in rs):.1f}/{total} "
            f"| {statistics.mean(r['attempts'] for r in rs):.1f} "
            f"| {statistics.mean(r['seconds'] for r in rs):.0f} "
            f"| {sum(r['final_ok'] for r in rs)}/{len(rs)} runs |"
        )
    for model, err in errors.items():
        lines.append(f"| {model} | error | | | | {err} |")

    lines += ["", "## Per-file attempts (all runs)", ""]
    files = list(next(iter(stats.values()))[0]["files"]) if stats else []
    lines.append("| Model | Run | " + " | ".join(files) + " |")
    lines.append("|---|---|" + "---|" * len(files))
    for model, rs in stats.items():
        for i, r in enumerate(rs, 1):
            cells = []
            for f in files:
                status, attempts = r["files"].get(f, ("?", 0))
                cells.append(f"{attempts} ✓" if status == "migrated" else f"{status}")
            lines.append(f"| {model} | {i} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description="Compare Ollama models on the migration task.")
    p.add_argument("--models", nargs="+", required=True, help="Ollama model names")
    p.add_argument("--project", default="sample_project")
    p.add_argument("--runs", type=int, default=1, help="repeats per model (LLMs are non-deterministic)")
    p.add_argument("--retries", type=int, default=3)
    p.add_argument("--out", default="comparison_runs")
    args = p.parse_args()

    project, root = Path(args.project), Path(args.out)
    root.mkdir(exist_ok=True)

    stats, errors = {}, {}
    for model in args.models:
        print(f"\n{'=' * 60}\nMODEL: {model}\n{'=' * 60}")
        try:
            stats[model] = [run_once(model, i, project, root, args.retries)
                            for i in range(1, args.runs + 1)]
        except Exception as exc:  # e.g. model not pulled, Ollama not running
            print(f"  skipping {model}: {exc}")
            errors[model] = str(exc).splitlines()[0][:60]

    if not stats:
        raise SystemExit("No model completed a run.")
    report = build_report(project, args.runs, stats, errors)
    (root / "COMPARISON.md").write_text(report, encoding="utf-8")
    print("\n" + report)
    print(f"Saved to {root / 'COMPARISON.md'}")


if __name__ == "__main__":
    main()
