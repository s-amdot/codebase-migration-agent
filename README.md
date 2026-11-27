# Codebase Migration Agent

A local LLM agent that migrates a Python 2 project to Python 3 using [Ollama](https://ollama.com).
It rewrites one file at a time, runs that file's tests, and feeds any failure back to the model
until the tests pass. If a file can't be fixed, it is rolled back to the original.

Built as a learning project to understand agent loops, test-driven feedback, and how small
local models compare on the same task.

## How it works

1. Copy the project to `migrated_output/` (the original is never modified).
2. Run the tests once as a baseline (they fail, since the code is Python 2).
3. Sort files by their imports so dependencies are migrated first.
4. For each file: ask the model to rewrite it, syntax-check the result, then run `tests/test_<name>.py`.
   On failure, send the error back to the model and retry (3 attempts by default). Roll back if all attempts fail.
5. Run the full test suite and write `MIGRATION_REPORT.md`.

## Results

Three local models were run twice each on the included sample project (3 files, Python 2 patterns such as
`xrange`, `has_key`, `print` statements, `except X, e`, `unicode`, and integer division).

| Model | Files migrated | First-try passes | Avg attempts | Avg time (s) | Full suite passed |
|-------|----------------|------------------|--------------|--------------|-------------------|
| qwen2.5-coder:3b | 3.0 / 3 | 2.0 / 3 | 5.0 | 89 | 2 / 2 runs |
| qwen2.5-coder:7b | 3.0 / 3 | 2.0 / 3 | 5.0 | 219 | 2 / 2 runs |
| llama3.1:8b | 2.0 / 3 | 2.0 / 3 | 5.0 | 238 | 0 / 2 runs |

Attempts per file (same in both runs for every model):

| Model | utils.py | inventory.py | report.py |
|-------|----------|--------------|-----------|
| qwen2.5-coder:3b | 1 | 1 | 3 |
| qwen2.5-coder:7b | 1 | 1 | 3 |
| llama3.1:8b | 1 | 1 | failed after 3 |

### What I observed

- Both Qwen coder models migrated every file and passed the full suite in both runs. The 3B model was
  about 2.5x faster than the 7B model with the same success rate on this project.
- `report.py` was the hardest file for every model. Both Qwen models needed 3 attempts, and Llama 3.1 8B
  failed it in both runs, so its final suite never passed. The file contains a str/bytes/unicode change
  (`to_unicode`), which I suspect is the cause, but I have not yet confirmed this from the failed attempts.
- A larger model was not better here. A coding-specific 3B model beat a general-purpose 8B model.

### Limitations

- The sample project is only 3 files and each model was run twice, so these results show a trend and are
  not a benchmark.
- Runs were on CPU, so timings reflect my laptop and will differ elsewhere.
- Tests only check what they cover. A migration that passes the tests can still change untested behavior.

## Project structure

```
codebase-migration-agent/
├── main.py                  # CLI: migrate one project with one model
├── compare_models.py        # run several models and write a comparison table
├── requirements.txt
├── migration_agent/
│   ├── agent.py             # retry loop, dependency ordering, report
│   ├── llm.py               # Ollama wrapper + code extraction
│   ├── prompts.py
│   └── tools.py             # find files, run pytest, import ordering
└── sample_project/          # Python 2 code + tests to migrate
```

## Setup

Requires Python 3.9+ and Ollama.

```bash
# 1. Pull a model
ollama pull qwen2.5-coder:7b        # use qwen2.5-coder:3b if you have 8 GB RAM

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate               # Windows (Command Prompt)
source venv/bin/activate            # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt
```

## Usage

Migrate the sample project:

```bash
python main.py --model qwen2.5-coder:7b
```

Options: `--project <path>`, `--out <path>`, `--retries 5`, `--force` (overwrite the output folder).
The migrated copy and a `MIGRATION_REPORT.md` are written to `migrated_output/`.

Compare several models (pull each one first):

```bash
python compare_models.py --models qwen2.5-coder:3b qwen2.5-coder:7b llama3.1:8b --runs 2
```

The summary is saved to `comparison_runs/COMPARISON.md`. Use `--runs 2` or more, since LLM output varies.

## Next steps

- Save the error from every failed attempt so I can see exactly what each model got wrong.
- Expand the sample project to 8 to 10 files for more reliable comparisons.
- Add a second migration type (Flask to FastAPI).
- Try a tool-calling version where the model chooses when to read files and run tests, and compare it to this fixed loop.
