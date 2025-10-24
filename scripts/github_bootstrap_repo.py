#!/usr/bin/env python3
"""bootstrap_repo.py
Purpose: One-time bootstrap helper that prepares the local workspace, wires VS Code auto-env hooks, and performs the initial git handshake for a new project.
Inputs: CLI flags (see --help) including --repo-url, --branch, --commit-message, and --venv-dir.
Outputs: Updates to .vscode/autoenv scripts, .vscode/settings.json, optional requirements.txt, git repository initialization with the first push.
Dependencies: Python 3.9+, git CLI, existing project instruction files under the repo root.
"""
from __future__ import annotations


# Default repository URL (edit this to match your target repository)
DEFAULT_REPO_URL = "https://github.com/gradient-systematics/I-66_TollRateAndVideoDataMerge"


import argparse
import json
import os
import platform
import subprocess
import sys
from pathlib import Path
from typing import Dict, Iterable, List

AUTOENV_BAT = r"""@echo off
setlocal

REM Prefer a project-local venv if it exists
if exist "%CD%\.venv\Scripts\activate.bat" (
  call "%CD%\.venv\Scripts\activate.bat"
  echo [autoenv] Activated .venv
) else (
  echo [autoenv] .venv not found; using system/default Python
)
"""

AUTOENV_SH = r"""#!/usr/bin/env bash
set -euo pipefail
if [[ -f "$PWD/.venv/bin/activate" ]]; then
  # shellcheck disable=SC1091
  source "$PWD/.venv/bin/activate"
  echo "[autoenv] Activated .venv"
else
  echo "[autoenv] .venv not found; using system/default Python"
fi
"""

class BootstrapError(RuntimeError):
    """Raised when the bootstrap process cannot continue."""


def info(message: str) -> None:
    print(f"[INFO] {message}")


def warn(message: str) -> None:
    print(f"[WARN] {message}")


def fail(message: str) -> None:
    raise BootstrapError(message)


def parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepare workspace artifacts and perform the initial git push."
    )
    parser.add_argument(
        "--repo-url",
        default=DEFAULT_REPO_URL,
        help=f"Remote repository URL (default: {DEFAULT_REPO_URL})",
    )
    parser.add_argument(
        "--branch",
        default="main",
        help="Primary branch name to create (default: main)",
    )
    parser.add_argument(
        "--commit-message",
        default="Initial commit",
        help="Commit message for the first commit (default: Initial commit)",
    )
    parser.add_argument(
        "--venv-dir",
        default=".venv",
        help="Virtual environment directory relative to repo root (default: .venv)",
    )
    parser.add_argument(
        "--skip-freeze",
        action="store_true",
        help="Skip requirements.txt generation",
    )
    parser.add_argument(
        "--no-push",
        action="store_true",
        help="Stop after creating commits without pushing to remote",
    )
    parser.add_argument(
        "--repo-root",
        default=None,
        help="Explicit path to the repository root (defaults to script/../)",
    )
    return parser.parse_args(list(argv) if argv is not None else None)


def ensure_repo_root(path: Path) -> Path:
    repo_root = path.resolve()
    if not repo_root.is_dir():
        fail(f"Repository root {repo_root} is not a directory")
    return repo_root


def write_text_if_changed(path: Path, content: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        current = path.read_text(encoding="utf-8")
        if current == content:
            return "skip"
        path.write_text(content, encoding="utf-8")
        return "update"
    path.write_text(content, encoding="utf-8")
    return "create"


def ensure_autoenv_files(repo_root: Path) -> List[str]:
    statuses: List[str] = []
    vscode_dir = repo_root / ".vscode"
    vscode_dir.mkdir(exist_ok=True)

    bat_path = vscode_dir / "autoenv.bat"
    status = write_text_if_changed(bat_path, AUTOENV_BAT)
    if status != "skip":
        statuses.append(f"{status}: {bat_path.relative_to(repo_root)}")

    sh_path = vscode_dir / "autoenv.sh"
    status = write_text_if_changed(sh_path, AUTOENV_SH)
    if status != "skip":
        os.chmod(sh_path, 0o755)
        statuses.append(f"{status}: {sh_path.relative_to(repo_root)}")

    if statuses:
        info("autoenv scripts refreshed")
    else:
        info("autoenv scripts already up-to-date")

    return statuses


def load_json(path: Path) -> Dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        warn(f"settings.json at {path} is not valid JSON; starting fresh copy")
        return {}


def dump_json(path: Path, data: Dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def merge_vscode_settings(repo_root: Path, venv_dir: str) -> str | None:
    settings_path = repo_root / ".vscode" / "settings.json"
    existing = load_json(settings_path)
    updated = json.loads(json.dumps(existing)) if existing else {}

    updated.setdefault("terminal.integrated.cwd", "${workspaceFolder}")

    if os.name == "nt":
        profiles = updated.setdefault("terminal.integrated.profiles.windows", {})
        profiles["AutoEnv (Cmd)"] = {
            "path": "C:\\Windows\\System32\\cmd.exe",
            "args": ["/k", ".vscode\\autoenv.bat"],
        }
        updated["terminal.integrated.defaultProfile.windows"] = "AutoEnv (Cmd)"
    else:
        if platform.system() == "Darwin":
            key = "terminal.integrated.profiles.osx"
            default_key = "terminal.integrated.defaultProfile.osx"
            shell_path = "/bin/zsh"
        else:
            key = "terminal.integrated.profiles.linux"
            default_key = "terminal.integrated.defaultProfile.linux"
            shell_path = "/bin/bash"
        profiles = updated.setdefault(key, {})
        profiles["AutoEnv (shell)"] = {
            "path": shell_path,
            "args": ["-lc", "source .vscode/autoenv.sh"],
        }
        updated[default_key] = "AutoEnv (shell)"

    venv_path = repo_root / venv_dir
    if os.name == "nt":
        interpreter = venv_path / "Scripts" / "python.exe"
        interpreter_hint = "${workspaceFolder}\\.venv\\Scripts\\python.exe"
    else:
        interpreter = venv_path / "bin" / "python"
        interpreter_hint = "${workspaceFolder}/.venv/bin/python"
    if interpreter.exists():
        updated["python.defaultInterpreterPath"] = interpreter_hint

    if updated == existing:
        info("VS Code settings already configured")
        return None

    dump_json(settings_path, updated)
    info("VS Code settings merged")
    return f"update: {settings_path.relative_to(repo_root)}"


def ensure_gitignore(repo_root: Path) -> None:
    gitignore_path = repo_root / ".gitignore"
    if not gitignore_path.exists():
        fail("Expected .gitignore at repository root. Populate templates before running bootstrap.")
    info("Existing .gitignore detected; leaving untouched")


def freeze_requirements(repo_root: Path, venv_dir: str) -> bool:
    venv_path = repo_root / venv_dir
    candidates = [
        venv_path / "Scripts" / "python.exe",
        venv_path / "bin" / "python",
    ]
    python_exec = next((p for p in candidates if p.exists()), None)
    if python_exec is None:
        warn(f"No python executable found in {venv_dir}; skipped requirements.txt")
        return False

    result = subprocess.run(
        [str(python_exec), "-m", "pip", "freeze"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        warn("pip freeze failed; requirements.txt not written")
        if result.stderr.strip():
            warn(result.stderr.strip())
        return False

    requirements_path = repo_root / "requirements.txt"
    requirements_path.write_text(result.stdout, encoding="utf-8")
    info("requirements.txt generated")
    return True


def run_git_commands(
    repo_root: Path,
    repo_url: str,
    branch: str,
    commit_message: str,
    no_push: bool,
) -> List[str]:
    changes: List[str] = []
    git_dir = repo_root / ".git"
    if git_dir.exists():
        warn("Existing .git directory detected; skipping git init")
        return changes

    info("Initializing git repository (per GIT_WORKFLOW.md section 1)")
    subprocess.run(["git", "init"], cwd=repo_root, check=True)

    subprocess.run(["git", "add", "."], cwd=repo_root, check=True)

    try:
        subprocess.run(["git", "commit", "-m", commit_message], cwd=repo_root, check=True)
    except subprocess.CalledProcessError:
        warn("Initial commit skipped (nothing to commit)")

    subprocess.run(["git", "branch", "-M", branch], cwd=repo_root, check=True)
    subprocess.run(["git", "remote", "remove", "origin"], cwd=repo_root, check=False)
    subprocess.run(["git", "remote", "add", "origin", repo_url], cwd=repo_root, check=True)
    changes.append("create: .git/")

    if not no_push:
        info("Pushing to remote origin — confirm credentials if prompted")
        subprocess.run(["git", "push", "-u", "origin", branch], cwd=repo_root, check=True)
        info(f"Initial push to {repo_url} completed")
    else:
        warn("--no-push supplied; remote not updated")

    return changes


def main(argv: Iterable[str] | None = None) -> None:
    args = parse_args(argv)

    script_path = Path(__file__).resolve()
    default_root = script_path.parent.parent
    repo_root = Path(args.repo_root).expanduser() if args.repo_root else default_root
    repo_root = ensure_repo_root(repo_root)

    info(f"Using repository root: {repo_root}")

    changes: List[str] = []

    changes.extend(ensure_autoenv_files(repo_root))

    settings_change = merge_vscode_settings(repo_root, args.venv_dir)
    if settings_change:
        changes.append(settings_change)

    ensure_gitignore(repo_root)

    if not args.skip_freeze:
        freeze_success = freeze_requirements(repo_root, args.venv_dir)
        if freeze_success:
            changes.append("update: requirements.txt")
    else:
        info("Skipping requirements.txt generation by request")

    try:
        git_changes = run_git_commands(
            repo_root=repo_root,
            repo_url=args.repo_url,
            branch=args.branch,
            commit_message=args.commit_message,
            no_push=args.no_push,
        )
        changes.extend(git_changes)
    except subprocess.CalledProcessError as exc:
        fail(f"Git command failed with exit code {exc.returncode}")

    if changes:
        info("Artifacts updated:")
        for item in changes:
            print(f"  - {item}")
    else:
        info("No file changes were necessary")

    change_log_hint = (
        "CHANGE_LOG.md"
        if (repo_root / "CHANGE_LOG.md").exists()
        else "docs/templates/CHANGE_LOG.md"
        if (repo_root / "docs/templates/CHANGE_LOG.md").exists()
        else "CHANGE_LOG.md"
    )

    print("\nNext steps:")
    print(f"  1. Review {change_log_hint} and record this bootstrap run.")
    if args.no_push:
        print("  2. Run git push -u origin {branch} when ready.".format(branch=args.branch))
    else:
        print("  2. Invite collaborators to clone the repository.")
    print("  3. Confirm VS Code terminals auto-activate the virtual environment.")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except BootstrapError as err:
        print(f"[ERROR] {err}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n[WARN] Aborted by user")
        sys.exit(130)
