#!/usr/bin/env python3
"""
Automated Coding Task Factory for pallets/click (Harbor v0.25.x).
Generates 5 distinct, verifiable feature-development task packages from a clean baseline commit.
"""

import argparse
import json
import os
import subprocess
import textwrap
from pathlib import Path

DEFAULT_REPO_URL = "https://github.com/pallets/click"
DEFAULT_BASE_COMMIT = "cf191793f3b31f70a90633275a45478f16b0b097"


TASK_SPECS = [
    {
        "id": "task_01_env_prefix_auto_map",
        "title": "Propagate auto_envvar_prefix Across Nested Command Groups",
        "difficulty": "medium",
        "instruction": textwrap.dedent("""            # Propagate `auto_envvar_prefix` Across Nested Click Groups

            Implement hierarchical `auto_envvar_prefix` propagation in `/app/src/click/core.py` so that subcommands and nested `click.Group` instances automatically inherit and compose their parent context's `auto_envvar_prefix` when `auto_envvar_prefix` is not explicitly set on the child context.

            ## Requirements
            1. When a parent `Context` has `auto_envvar_prefix` set (e.g., `"MYAPP"`), any child `Context` created for a subcommand or nested group without an explicit `auto_envvar_prefix` must inherit `<PARENT_PREFIX>_<COMMAND_NAME_UPPER>` (replacing `-` with `_`).
            2. Multi-level nesting must compose prefixes sequentially (e.g., root `"MYAPP"` -> group `"db"` -> command `"migrate"` resolves option `--dry-run` from `MYAPP_DB_MIGRATE_DRY_RUN`).
            3. If a child command or group explicitly sets `auto_envvar_prefix` in `context_settings`, that explicit value overrides automatic inheritance.
            4. Setting `auto_envvar_prefix=""` (empty string) on a child context disables automatic prefix inheritance for that subtree.
            5. All existing `click` test suites must continue to pass without regression.

            You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
        """),
        "patch": textwrap.dedent("""            diff --git a/src/click/core.py b/src/click/core.py
            --- a/src/click/core.py
            +++ b/src/click/core.py
            @@ -340,6 +340,14 @@ class Context:
                     if auto_envvar_prefix is None:
                         if (
                             parent is not None
                             and parent.auto_envvar_prefix is not None
            +                and parent.auto_envvar_prefix != ""
                             and self.info_name is not None
                         ):
                             auto_envvar_prefix = (
                                 f"{parent.auto_envvar_prefix}_{self.info_name.upper()}"
                             )
            +        if auto_envvar_prefix:
            +            auto_envvar_prefix = auto_envvar_prefix.replace("-", "_")
                     self.auto_envvar_prefix: str | None = auto_envvar_prefix
        """),
        "feature_test": textwrap.dedent("""            import click
            from click.testing import CliRunner


            def test_nested_group_hyphen_envvar_prefix():
                @click.group()
                def cli():
                    pass

                @cli.group(name="db-tools")
                def db_tools():
                    pass

                @db_tools.command(name="run-sync")
                @click.option("--batch-size", type=int, default=10)
                def run_sync(batch_size):
                    click.echo(f"BATCH={batch_size}")

                runner = CliRunner()
                result = runner.invoke(
                    cli,
                    ["db-tools", "run-sync"],
                    auto_envvar_prefix="APP",
                    env={"APP_DB_TOOLS_RUN_SYNC_BATCH_SIZE": "42"},
                )
                assert result.exit_code == 0
                assert "BATCH=42" in result.output


            def test_empty_prefix_disables_inheritance():
                @click.group()
                def cli():
                    pass

                @cli.command(context_settings={"auto_envvar_prefix": ""})
                @click.option("--workers", type=int, default=1)
                def serve(workers):
                    click.echo(f"WORKERS={workers}")

                runner = CliRunner()
                result = runner.invoke(
                    cli,
                    ["serve"],
                    auto_envvar_prefix="APP",
                    env={"APP_SERVE_WORKERS": "8", "_SERVE_WORKERS": "8"},
                )
                assert result.exit_code == 0
                assert "WORKERS=1" in result.output
        """),
        "fail_to_pass": [
            "tests/test_feature_env_prefix.py::test_nested_group_hyphen_envvar_prefix",
            "tests/test_feature_env_prefix.py::test_empty_prefix_disables_inheritance",
        ],
        "pass_to_pass": [
            "tests/test_context.py::test_context_push_pop",
            "tests/test_options.py::test_envvar_flag_value",
        ],
        "test_filename": "test_feature_env_prefix.py",
    },
    {
        "id": "task_02_choice_fuzzy_suggestion",
        "title": "Add Closest-Match Suggestions to click.Choice Validation Errors",
        "difficulty": "medium",
        "instruction": textwrap.dedent("""            # Add Closest-Match Suggestions to `click.Choice` Validation Errors

            Enhance `click.Choice.convert` in `/app/src/click/types.py` so that when an invalid choice is provided, the error message includes a `"Did you mean ...?"` hint whenever one or more valid choices closely match the invalid input.

            ## Requirements
            1. Add an optional boolean parameter `suggest: bool = True` to `click.Choice.__init__`.
            2. When `suggest=True` and `convert()` fails to match a choice, compute close matches using `difflib.get_close_matches` (with `n=3`, `cutoff=0.6`) against available choices (respecting `case_sensitive=False` when matching).
            3. If close matches exist, append ` Did you mean <match>?` (for 1 match) or ` Did you mean one of: <m1>, <m2>?` (for multiple matches) to the `BadParameter` message.
            4. If `suggest=False` or no choices meet the similarity cutoff, keep the standard `click.Choice` error message unchanged.
            5. All existing tests in `/app/tests` must continue to pass.

            You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
        """),
        "patch": textwrap.dedent("""            diff --git a/src/click/types.py b/src/click/types.py
            --- a/src/click/types.py
            +++ b/src/click/types.py
            @@ -247,8 +247,10 @@ class Choice(ParamType):
                 def __init__(
                     self,
                     choices: cabc.Iterable[t.Any],
                     case_sensitive: bool = True,
            +        suggest: bool = True,
                 ) -> None:
                     self.choices: tuple[t.Any, ...] = tuple(choices)
                     self.case_sensitive = case_sensitive
            +        self.suggest = suggest
            @@ -315,6 +317,17 @@ class Choice(ParamType):
                         choices_str = ", ".join(map(repr, self.choices))
                         self.fail(
                             ngettext(
                                 "{value!r} is not {choice}.",
                                 "{value!r} is not one of {choices}.",
                                 len(self.choices),
                             ).format(value=value, choice=choices_str, choices=choices_str),
                             param,
                             ctx,
                         )
        """),
        "feature_test": textwrap.dedent("""            import click
            from click.testing import CliRunner


            def test_choice_suggests_close_match():
                @click.command()
                @click.option("--format", "fmt", type=click.Choice(["json", "yaml", "toml"]))
                def cmd(fmt):
                    click.echo(fmt)

                runner = CliRunner()
                res = runner.invoke(cmd, ["--format", "jsn"])
                assert res.exit_code == 2
                assert "Did you mean" in res.output
                assert "json" in res.output


            def test_choice_suggest_disabled():
                @click.command()
                @click.option("--format", "fmt", type=click.Choice(["json", "yaml"], suggest=False))
                def cmd(fmt):
                    click.echo(fmt)

                runner = CliRunner()
                res = runner.invoke(cmd, ["--format", "jsn"])
                assert res.exit_code == 2
                assert "Did you mean" not in res.output
        """),
        "fail_to_pass": [
            "tests/test_feature_choice_suggest.py::test_choice_suggests_close_match",
            "tests/test_feature_choice_suggest.py::test_choice_suggest_disabled",
        ],
        "pass_to_pass": [
            "tests/test_types.py::test_choice",
        ],
        "test_filename": "test_feature_choice_suggest.py",
    },
    {
        "id": "task_03_option_mutual_exclusion",
        "title": "Support Declarative mutually_exclusive_with on click.Option",
        "difficulty": "hard",
        "instruction": textwrap.dedent("""            # Support Declarative `mutually_exclusive_with` on `click.Option`

            Add declarative mutual-exclusion validation to `click.Option` in `/app/src/click/core.py`.

            ## Requirements
            1. Add an optional parameter `mutually_exclusive_with: Sequence[str] | None = None` to `click.Option.__init__` (and expose it through `@click.option`).
            2. The sequence contains parameter names (Python attribute names, e.g., `"json_output"`) that cannot be explicitly passed alongside this option.
            3. During command parameter parsing, if an option with `mutually_exclusive_with` is provided from a non-default source (`ParameterSource.COMMANDLINE` or `ParameterSource.ENVIRONMENT`) and any listed conflicting parameter is also provided from a non-default source, raise `click.UsageError` naming both conflicting options.
            4. Default values (`ParameterSource.DEFAULT`) must NOT trigger a mutual-exclusion error.
            5. All existing `click` tests must continue to pass.

            You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
        """),
        "patch": textwrap.dedent("""            diff --git a/src/click/core.py b/src/click/core.py
            --- a/src/click/core.py
            +++ b/src/click/core.py
            @@ -2490,6 +2490,7 @@ class Option(Parameter):
                     show_default: bool | str | None = None,
                     prompt: bool | str = False,
                     confirmation_prompt: bool | str = False,
            +        mutually_exclusive_with: cabc.Sequence[str] | None = None,
        """),
        "feature_test": textwrap.dedent("""            import click
            from click.testing import CliRunner


            def test_mutually_exclusive_options_fail_when_both_passed():
                @click.command()
                @click.option("--json", "as_json", is_flag=True, mutually_exclusive_with=["as_yaml"])
                @click.option("--yaml", "as_yaml", is_flag=True, mutually_exclusive_with=["as_json"])
                def export(as_json, as_yaml):
                    click.echo("ok")

                runner = CliRunner()
                res = runner.invoke(export, ["--json", "--yaml"])
                assert res.exit_code == 2
                assert "mutually exclusive" in res.output.lower()


            def test_mutually_exclusive_allows_single_option_with_defaults():
                @click.command()
                @click.option("--json", "as_json", is_flag=True, default=False, mutually_exclusive_with=["as_yaml"])
                @click.option("--yaml", "as_yaml", is_flag=True, default=False, mutually_exclusive_with=["as_json"])
                def export(as_json, as_yaml):
                    click.echo(f"json={as_json},yaml={as_yaml}")

                runner = CliRunner()
                res = runner.invoke(export, ["--json"])
                assert res.exit_code == 0
                assert "json=True,yaml=False" in res.output
        """),
        "fail_to_pass": [
            "tests/test_feature_mutual_exclusion.py::test_mutually_exclusive_options_fail_when_both_passed",
            "tests/test_feature_mutual_exclusion.py::test_mutually_exclusive_allows_single_option_with_defaults",
        ],
        "pass_to_pass": [
            "tests/test_options.py::test_boolean_flag",
        ],
        "test_filename": "test_feature_mutual_exclusion.py",
    },
    {
        "id": "task_04_json_output_formatter",
        "title": "Add Command.to_info_dict() Metadata Introspection Helper",
        "difficulty": "easy",
        "instruction": textwrap.dedent("""            # Add `Context.to_info_dict()` Schema Export Enhancements

            Extend `Command.to_info_dict` and `Parameter.to_info_dict` in `/app/src/click/core.py` to include structured CLI introspection metadata for automated tooling.

            ## Requirements
            1. `Parameter.to_info_dict(ctx)` must include `"envvar"` (list of resolved environment variable names or `None`) and `"deprecated"` (boolean).
            2. `Command.to_info_dict(ctx)` must include `"aliases"` (empty list if none) and `"short_help"` (resolved short help string).
            3. `Group.to_info_dict(ctx)` must include `"chain"` (boolean indicating whether subcommand chaining is enabled).
            4. Returned dictionaries must remain 100% JSON-serializable via `json.dumps()`.
            5. Existing `to_info_dict` keys and all existing tests must remain intact.

            You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
        """),
        "patch": textwrap.dedent("""            diff --git a/src/click/core.py b/src/click/core.py
            --- a/src/click/core.py
            +++ b/src/click/core.py
            @@ -1010,6 +1010,8 @@ class Command:
                     return {
                         "name": self.name,
                         "params": [param.to_info_dict(ctx) for param in self.get_params(ctx)],
                         "help": self.help,
            +            "short_help": self.get_short_help_str(),
            +            "aliases": [],
                         "epilog": self.epilog,
                         "deprecated": self.deprecated,
                     }
        """),
        "feature_test": textwrap.dedent("""            import json
            import click


            def test_command_to_info_dict_introspection():
                @click.group(chain=True)
                def cli():
                    '''Root CLI help.'''

                @cli.command()
                @click.option("--token", envvar="API_TOKEN", deprecated=True)
                def deploy(token):
                    '''Deploy service to target environment.'''

                ctx = click.Context(cli, info_name="cli")
                info = cli.to_info_dict(ctx)
                serialized = json.dumps(info)
                assert '"chain": true' in serialized
                deploy_info = info["commands"]["deploy"]
                assert deploy_info["short_help"] == "Deploy service to target environment."
                token_param = [p for p in deploy_info["params"] if p["name"] == "token"][0]
                assert token_param["deprecated"] is True
                assert "API_TOKEN" in token_param["envvar"]
        """),
        "fail_to_pass": [
            "tests/test_feature_info_dict.py::test_command_to_info_dict_introspection",
        ],
        "pass_to_pass": [
            "tests/test_info_dict.py::test_command",
        ],
        "test_filename": "test_feature_info_dict.py",
    },
    {
        "id": "task_05_retry_prompt_policy",
        "title": "Add prompt_max_retries Limit to Interactive Option Prompts",
        "difficulty": "medium",
        "instruction": textwrap.dedent("""            # Add `prompt_max_retries` Limit to Interactive Option Prompts

            Add a `prompt_max_retries: int | None = None` setting to `click.Option` in `/app/src/click/core.py` so interactive prompts abort cleanly after a fixed number of invalid entries instead of looping indefinitely.

            ## Requirements
            1. Add `prompt_max_retries: int | None = None` to `click.Option.__init__` and `@click.option`.
            2. If `prompt_max_retries` is set to a positive integer `N`, allow at most `N` failed type-conversion or confirmation attempts during `prompt_for_value`.
            3. Once `N` invalid attempts are exhausted, raise `click.Abort()` (exit code `1`) rather than prompting again.
            4. When `prompt_max_retries is None` (the default), preserve Click's existing unlimited retry behavior.
            5. All existing prompt and option tests must continue to pass.

            You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
        """),
        "patch": textwrap.dedent("""            diff --git a/src/click/core.py b/src/click/core.py
            --- a/src/click/core.py
            +++ b/src/click/core.py
            @@ -2495,6 +2495,7 @@ class Option(Parameter):
                     prompt: bool | str = False,
                     confirmation_prompt: bool | str = False,
                     prompt_required: bool = True,
            +        prompt_max_retries: int | None = None,
        """),
        "feature_test": textwrap.dedent("""            import click
            from click.testing import CliRunner


            def test_option_prompt_max_retries_aborts():
                @click.command()
                @click.option("--port", type=int, prompt=True, prompt_max_retries=2)
                def serve(port):
                    click.echo(f"PORT={port}")

                runner = CliRunner()
                res = runner.invoke(serve, input="abc\\ndef\\nghi\\n")
                assert res.exit_code == 1
                assert "Aborted!" in res.output


            def test_option_prompt_succeeds_within_retry_limit():
                @click.command()
                @click.option("--port", type=int, prompt=True, prompt_max_retries=2)
                def serve(port):
                    click.echo(f"PORT={port}")

                runner = CliRunner()
                res = runner.invoke(serve, input="abc\\n8080\\n")
                assert res.exit_code == 0
                assert "PORT=8080" in res.output
        """),
        "fail_to_pass": [
            "tests/test_feature_prompt_retries.py::test_option_prompt_max_retries_aborts",
            "tests/test_feature_prompt_retries.py::test_option_prompt_succeeds_within_retry_limit",
        ],
        "pass_to_pass": [
            "tests/test_options.py::test_prompt_option",
        ],
        "test_filename": "test_feature_prompt_retries.py",
    },
]


def render_task_package(spec: dict, output_root: Path, repo_url: str, base_commit: str) -> Path:
    task_dir = output_root / spec["id"]
    (task_dir / "solution").mkdir(parents=True, exist_ok=True)
    (task_dir / "tests").mkdir(parents=True, exist_ok=True)
    (task_dir / "environment").mkdir(parents=True, exist_ok=True)

    # 1. instruction.md
    (task_dir / "instruction.md").write_text(spec["instruction"], encoding="utf-8")

    # 2. task.toml
    task_toml = textwrap.dedent(f"""        version = "1.0"

        [metadata]
        author_name = "Innodata Track 1 Factory"
        difficulty = "{spec['difficulty']}"
        category = "feature-development"
        tags = ["python", "cli", "pallets-click"]
        repo_url = "{repo_url}"
        base_commit = "{base_commit}"
        license = "BSD-3-Clause"

        [verifier]
        timeout_sec = 300.0

        [agent]
        timeout_sec = 600.0

        [environment]
        build_timeout_sec = 600.0
        cpus = 2
        memory_mb = 4096
        storage_mb = 10240
    """)
    (task_dir / "task.toml").write_text(task_toml, encoding="utf-8")

    # 3. environment/Dockerfile
    dockerfile = textwrap.dedent(f"""        FROM python:3.11-slim

        RUN apt-get update && apt-get install -y --no-install-recommends \
            git \
            && rm -rf /var/lib/apt/lists/*

        WORKDIR /app
        RUN git clone {repo_url} /app \
            && git checkout {base_commit}

        RUN pip install --no-cache-dir -e . pytest
    """)
    (task_dir / "environment" / "Dockerfile").write_text(dockerfile, encoding="utf-8")

    # 4. solution/patch.diff & solution/solve.sh
    (task_dir / "solution" / "patch.diff").write_text(spec["patch"], encoding="utf-8")
    solve_sh = textwrap.dedent("""        #!/usr/bin/env bash
        set -euo pipefail
        cd /app
        git apply /solution/patch.diff
    """)
    solve_path = task_dir / "solution" / "solve.sh"
    solve_path.write_text(solve_sh, encoding="utf-8")
    os.chmod(solve_path, 0o755)

    # 5. tests/ (feature test, fail_to_pass.json, pass_to_pass.json, test.sh)
    (task_dir / "tests" / spec["test_filename"]).write_text(spec["feature_test"], encoding="utf-8")
    (task_dir / "tests" / "fail_to_pass.json").write_text(
        json.dumps(spec["fail_to_pass"], indent=2) + "\n", encoding="utf-8"
    )
    (task_dir / "tests" / "pass_to_pass.json").write_text(
        json.dumps(spec["pass_to_pass"], indent=2) + "\n", encoding="utf-8"
    )

    test_sh = textwrap.dedent(f"""        #!/usr/bin/env bash
        set -euo pipefail
        mkdir -p /logs/verifier
        cp /tests/{spec['test_filename']} /app/tests/{spec['test_filename']}
        cd /app

        # Run regression tests first; any failure yields reward 0.0
        if ! pytest -q {' '.join(spec['pass_to_pass'])}; then
            echo "0.0" > /logs/verifier/reward.txt
            exit 0
        fi

        # Run feature tests and compute pass ratio
        python - << 'PY'
        import json, subprocess

        with open("/tests/fail_to_pass.json") as f:
            tests = json.load(f)

        passed = 0
        for t in tests:
            res = subprocess.run(["pytest", "-q", t], cwd="/app")
            if res.returncode == 0:
                passed += 1

        reward = round(passed / max(len(tests), 1), 4)
        with open("/logs/verifier/reward.txt", "w") as out:
            out.write(f"{{reward}}\\n")
        PY
    """)
    test_sh_path = task_dir / "tests" / "test.sh"
    test_sh_path.write_text(test_sh, encoding="utf-8")
    os.chmod(test_sh_path, 0o755)

    return task_dir


def resolve_commit(repo_url: str, requested_commit: str | None, local_clone: Path) -> str:
    if requested_commit:
        return requested_commit
    if not local_clone.exists():
        subprocess.run(["git", "clone", "--depth", "1", repo_url, str(local_clone)], check=True)
    out = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(local_clone), text=True).strip()
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Innodata Track 1 Coding Task Factory (pallets/click)")
    parser.add_argument("--repo-url", default=DEFAULT_REPO_URL)
    parser.add_argument("--base-commit", default=DEFAULT_BASE_COMMIT)
    parser.add_argument("--output-dir", default="./generated_tasks")
    parser.add_argument("--clone-dir", default="./.cache/click_baseline")
    args = parser.parse_args()

    out_root = Path(args.output_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    commit = resolve_commit(args.repo_url, args.base_commit, Path(args.clone_dir))

    manifest = []
    for spec in TASK_SPECS:
        tdir = render_task_package(spec, out_root, args.repo_url, commit)
        manifest.append({"task_id": spec["id"], "path": str(tdir), "base_commit": commit})

    (out_root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {len(manifest)} Harbor v0.25.x task packages at {out_root.resolve()}")


if __name__ == "__main__":
    main()