# Automated Coding Task Factory (`pallets/click`) — Harbor v0.25.x

Automated feature-development task generation pipeline for **Innodata AI Hackathon — Track 1: Coding Task Factory**.

## Overview
- **Target Repository:** `https://github.com/pallets/click`
- **Baseline Commit (`base_commit`):** `cf191793f3b31f70a90633275a45478f16b0b097` (Release `8.3.x` / `8.5.x` stable baseline — replace with `git rev-parse HEAD` of your local clone if pinned to a specific release tag)
- **Harbor Version:** `0.25.x`
- **Generated Tasks:** 5 distinct, substantively different feature-development tasks conforming to Harbor's 5-component package structure (`instruction.md`, `solution/`, `tests/`, `environment/Dockerfile`, `task.toml`).

## Prerequisites
- Python 3.10+
- Docker (running daemon)
- Git
- Harbor CLI (`pip install "harbor==0.25.*"`)

## Quick Start

### 1. Generate the 5 Harbor Task Packages
```bash
python factory_pipeline.py --repo-url https://github.com/pallets/click --output-dir ./generated_tasks
```
*(Optional: pass `--use-llm` with `GEMINI_API_KEY` or `OPENAI_API_KEY` set in your environment to synthesize additional novel feature specifications dynamically.)*

### 2. Validate Tasks with Harbor v0.25.x
Run both mandatory validation passes (`nop` and `oracle`) on every generated task:

```bash
# Baseline check (must achieve reward = 0.0: feature tests fail, regression tests pass)
harbor run -p ./generated_tasks/task_01_env_prefix_auto_map -a nop -k 1 -o ./validation_logs/task_01_nop --no-delete -y

# Oracle check (must achieve reward = 1.0: all feature and regression tests pass)
harbor run -p ./generated_tasks/task_01_env_prefix_auto_map -a oracle -k 1 -o ./validation_logs/task_01_oracle --no-delete -y
```

Or run the automated batch validator across all 5 tasks:
```bash
bash run_validation_matrix.sh ./generated_tasks ./validation_logs
```

## Task Variation Strategy (5 Substantively Different Tasks)
1. **`task_01_env_prefix_auto_map`**: Automatic `auto_envvar_prefix` inheritance across nested `click.Group` hierarchies with explicit opt-out flags.
2. **`task_02_choice_fuzzy_suggestion`**: Case-insensitive `click.Choice` validation with Levenshtein-distance "Did you mean...?" suggestions on invalid input.
3. **`task_03_option_mutual_exclusion`**: Declarative `mutually_exclusive_with` parameter constraint enforcement during `Context` parsing.
4. **`task_04_json_output_formatter`**: Built-in `--format json` structured diagnostic & help metadata serialization on `click.Command`.
5. **`task_05_retry_prompt_policy`**: Configurable `prompt_max_retries` and fallback default behavior on `click.Option` interactive prompts.
