"""
Code tools — git repository analysis for Code Impact Agent.
Provides file tree, grep, file reading, and git diff capabilities.
"""

import os
import re
import subprocess
from pathlib import Path
from typing import Optional

try:
    import git as gitpython
    GIT_AVAILABLE = True
except ImportError:
    GIT_AVAILABLE = False

# Where repos are cloned/stored locally
REPOS_PATH = Path(__file__).parent.parent / "repos"
REPOS_PATH.mkdir(exist_ok=True)

# Max file size to read (bytes)
MAX_FILE_SIZE = 50_000
# Extensions to include in tree/grep
CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".rb",
    ".cs", ".cpp", ".c", ".h", ".rs", ".php", ".swift", ".kt",
    ".scala", ".r", ".sql", ".sh", ".yaml", ".yml", ".json", ".md",
    ".html", ".css", ".scss",
}
# Directories to skip
SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "env",
    "dist", "build", ".next", ".nuxt", "coverage", ".pytest_cache",
    "target", "vendor",
}


def _repo_dir(project_id: int) -> Path:
    return REPOS_PATH / f"project_{project_id}"


def clone_or_pull_repo(project_id: int, repo_url: str) -> dict:
    """Clone a git repo or pull latest if already cloned."""
    repo_dir = _repo_dir(project_id)
    try:
        if repo_dir.exists():
            if GIT_AVAILABLE:
                repo = gitpython.Repo(repo_dir)
                origin = repo.remotes.origin
                origin.pull()
                return {"status": "pulled", "path": str(repo_dir)}
            else:
                result = subprocess.run(
                    ["git", "-C", str(repo_dir), "pull"],
                    capture_output=True, text=True, timeout=120,
                )
                if result.returncode != 0:
                    return {"status": "error", "reason": result.stderr[:500]}
                return {"status": "pulled", "path": str(repo_dir)}
        else:
            repo_dir.mkdir(parents=True, exist_ok=True)
            result = subprocess.run(
                ["git", "clone", "--depth", "1", repo_url, str(repo_dir)],
                capture_output=True, text=True, timeout=300,
            )
            if result.returncode != 0:
                repo_dir.rmdir()
                return {"status": "error", "reason": result.stderr[:500]}
            return {"status": "cloned", "path": str(repo_dir)}
    except Exception as e:
        return {"status": "error", "reason": str(e)[:500]}


def get_file_tree(project_id: int, max_files: int = 200) -> str:
    """Return an indented file tree of the repo (code files only)."""
    repo_dir = _repo_dir(project_id)
    if not repo_dir.exists():
        return "[No repository cloned for this project]"

    lines = [f"Repository: {repo_dir.name}"]
    count = 0

    def _walk(path: Path, indent: int = 0):
        nonlocal count
        if count >= max_files:
            return
        try:
            entries = sorted(path.iterdir(), key=lambda p: (p.is_file(), p.name))
        except PermissionError:
            return

        for entry in entries:
            if entry.name.startswith(".") and entry.name != ".env.example":
                continue
            if entry.is_dir():
                if entry.name in SKIP_DIRS:
                    continue
                lines.append("  " * indent + f"📁 {entry.name}/")
                _walk(entry, indent + 1)
            elif entry.is_file() and entry.suffix.lower() in CODE_EXTENSIONS:
                if count >= max_files:
                    lines.append("  " * indent + f"... (truncated at {max_files} files)")
                    return
                lines.append("  " * indent + f"📄 {entry.name}")
                count += 1

    _walk(repo_dir)
    return "\n".join(lines)


def grep_codebase(
    project_id: int,
    pattern: str,
    file_glob: str = "**/*",
    max_results: int = 30,
) -> str:
    """Search for a regex pattern across the repo. Returns formatted matches."""
    repo_dir = _repo_dir(project_id)
    if not repo_dir.exists():
        return "[No repository cloned for this project]"

    try:
        regex = re.compile(pattern, re.IGNORECASE)
    except re.error as e:
        return f"[Invalid regex: {e}]"

    results = []
    for path in sorted(repo_dir.rglob(file_glob)):
        if not path.is_file():
            continue
        if path.suffix.lower() not in CODE_EXTENSIONS:
            continue
        if any(skip in path.parts for skip in SKIP_DIRS):
            continue
        if path.stat().st_size > MAX_FILE_SIZE:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
            for lineno, line in enumerate(text.splitlines(), 1):
                if regex.search(line):
                    rel = path.relative_to(repo_dir)
                    results.append(f"{rel}:{lineno}: {line.rstrip()}")
                    if len(results) >= max_results:
                        results.append(f"... (truncated at {max_results} matches)")
                        return "\n".join(results)
        except Exception:
            continue

    return "\n".join(results) if results else f"[No matches for pattern: {pattern}]"


def read_file(project_id: int, relative_path: str) -> str:
    """Read a file from the cloned repo."""
    repo_dir = _repo_dir(project_id)
    if not repo_dir.exists():
        return "[No repository cloned for this project]"

    # Prevent path traversal
    try:
        full_path = (repo_dir / relative_path).resolve()
        full_path.relative_to(repo_dir.resolve())  # raises if outside
    except (ValueError, Exception):
        return "[Invalid path]"

    if not full_path.exists():
        return f"[File not found: {relative_path}]"
    if full_path.stat().st_size > MAX_FILE_SIZE:
        return f"[File too large to read: {full_path.stat().st_size} bytes]"

    try:
        return full_path.read_text(encoding="utf-8", errors="ignore")
    except Exception as e:
        return f"[Error reading file: {e}]"


def get_recent_commits(project_id: int, n: int = 20) -> str:
    """Return the last N git commits as formatted text."""
    repo_dir = _repo_dir(project_id)
    if not repo_dir.exists():
        return "[No repository cloned for this project]"

    result = subprocess.run(
        ["git", "-C", str(repo_dir), "log", f"-{n}",
         "--pretty=format:%h %ad %s (%an)", "--date=short"],
        capture_output=True, text=True, timeout=30,
    )
    if result.returncode != 0:
        return f"[git log failed: {result.stderr[:200]}]"
    return result.stdout or "[No commits found]"


def get_repo_stats(project_id: int) -> dict:
    """Return basic repo stats."""
    repo_dir = _repo_dir(project_id)
    if not repo_dir.exists():
        return {"cloned": False}

    file_count = sum(
        1 for p in repo_dir.rglob("*")
        if p.is_file()
        and p.suffix.lower() in CODE_EXTENSIONS
        and not any(s in p.parts for s in SKIP_DIRS)
    )

    result = subprocess.run(
        ["git", "-C", str(repo_dir), "rev-parse", "--abbrev-ref", "HEAD"],
        capture_output=True, text=True, timeout=10,
    )
    branch = result.stdout.strip() if result.returncode == 0 else "unknown"

    result2 = subprocess.run(
        ["git", "-C", str(repo_dir), "remote", "get-url", "origin"],
        capture_output=True, text=True, timeout=10,
    )
    remote_url = result2.stdout.strip() if result2.returncode == 0 else ""

    return {
        "cloned": True,
        "branch": branch,
        "remote_url": remote_url,
        "code_file_count": file_count,
        "repo_path": str(repo_dir),
    }


def delete_repo(project_id: int) -> bool:
    """Remove the cloned repo for a project."""
    import shutil
    repo_dir = _repo_dir(project_id)
    if repo_dir.exists():
        shutil.rmtree(repo_dir, ignore_errors=True)
        return True
    return False
