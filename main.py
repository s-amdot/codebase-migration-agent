import argparse
import shutil
import sys
from pathlib import Path

from migration_agent.agent import migrate_project


def main():
    p = argparse.ArgumentParser(description="Migrate a Python 2 project to Python 3 using a local Ollama model.")
    p.add_argument("--project", default="sample_project", help="path to the project to migrate")
    p.add_argument("--out", default="migrated_output", help="where to write the migrated copy")
    p.add_argument("--model", default="qwen2.5-coder:7b", help="Ollama model name")
    p.add_argument("--retries", type=int, default=3, help="max attempts per file")
    p.add_argument("--force", action="store_true", help="overwrite the output folder if it exists")
    args = p.parse_args()

    src, out = Path(args.project), Path(args.out)
    if not src.exists():
        sys.exit(f"Project not found: {src}")
    if out.exists():
        if not args.force:
            sys.exit(f"{out} already exists. Use --force to overwrite.")
        shutil.rmtree(out)

    results = migrate_project(src, out, args.model, args.retries)
    ok = sum(r.status == "migrated" for r in results)
    print(f"\nDone: {ok}/{len(results)} files migrated. See {out}/MIGRATION_REPORT.md")


if __name__ == "__main__":
    main()
