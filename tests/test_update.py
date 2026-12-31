"""`copier update` between two tags of the template applies cleanly to a project nobody changed since it was rendered."""

import shutil
import subprocess
import tomllib
from pathlib import Path
from typing import Any

import pytest
from copier import run_update

from tests.projects import TMP, Answers, render, template_copy

ANSWERS = Answers("python", example=True, claude_skills=True)
ADDED = "This line arrives with the second tag."


@pytest.fixture
def isolated_git(monkeypatch: pytest.MonkeyPatch) -> Path:
    """Git without the user's or the system's configuration, committing as a test author, in a scratch folder; new
    repositories get no sample hooks, from an empty template folder."""
    scratch = TMP / "update"
    shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir(parents=True)
    hooks = scratch / "git-template"
    hooks.mkdir()
    config = scratch / "gitconfig"
    config.write_text(f"[init]\n\tdefaultBranch = main\n\ttemplateDir = {hooks}\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "template tests")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "template-tests@example.invalid")
    return scratch


def user_answers() -> dict[str, Any]:
    """The answers of the update test, as a user gives them: without the hidden addon_path. Copier renders the project's
    previous version from the answers file alone, which holds no hidden answer, so a hidden answer at the first render
    would differ from that replay and conflict. The test needs no uv sync, so it takes the add-on's default source."""
    return {key: value for key, value in ANSWERS.data().items() if key != "addon_path"}


def git(cwd: Path, *arguments: str) -> str:
    done = subprocess.run(["git", *arguments], cwd=cwd, capture_output=True, text=True, check=False)
    assert done.returncode == 0, f"git {' '.join(arguments)} failed in {cwd}:\n{done.stdout}\n{done.stderr}"
    return done.stdout


def commit_all(repository: Path, message: str) -> None:
    git(repository, "add", "--all")
    git(repository, "commit", "--quiet", "--message", message)


def test_an_untouched_project_updates_to_the_next_tag_without_conflicts(isolated_git: Path) -> None:
    template = template_copy(isolated_git / "template")
    git(template, "init", "--quiet")
    commit_all(template, "first version")
    git(template, "tag", "v0.1.0")

    project = render(template, isolated_git / "project", user_answers(), vcs_ref="v0.1.0")
    git(project, "init", "--quiet")
    commit_all(project, "rendered")

    readme = template / "template" / "README.md.jinja"
    readme.write_text(readme.read_text() + f"\n{ADDED}\n")
    commit_all(template, "second version")
    git(template, "tag", "v0.2.0")

    run_update(project, defaults=True, overwrite=True, quiet=True, vcs_ref="v0.2.0", conflict="rej")

    assert not list(project.rglob("*.rej"))
    changed = sorted(line[3:] for line in git(project, "status", "--porcelain").splitlines())
    assert changed == [".copier-answers.yml", "README.md"]
    assert ADDED in (project / "README.md").read_text()
    assert "_commit: v0.2.0" in (project / ".copier-answers.yml").read_text()
    source = tomllib.loads((project / "pyproject.toml").read_text())["tool"]["uv"]["sources"]["fastmcp-semantic"]
    assert source.keys() == {"git", "tag"}
    assert source["git"] == "https://github.com/jangrau13/fastmcp-semantic"
