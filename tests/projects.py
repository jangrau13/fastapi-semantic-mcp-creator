"""Projects rendered from the template into tmp/, with the add-on taken from a local checkout, and commands run in them."""

import itertools
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from copier import run_copy

ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT / "tmp"
ADDON = Path(os.environ.get("FASTMCP_SEMANTIC_PATH", ROOT.parent / "fastmcp-semantic")).resolve()
"""The local add-on checkout the rendered projects depend on, through the hidden answer addon_path."""

PROJECT_NAME = "demo-desk"
PACKAGE = "demo_desk"
NAMESPACE = "https://demo-desk.example/terms#"
ONTOLOGY_IRI = "https://demo-desk.example/onto#"


@dataclass(frozen=True)
class Answers:
    """The answers that vary between rendered projects; every other answer keeps its default."""

    ontology_source: str
    example: bool
    claude_skills: bool

    @property
    def slug(self) -> str:
        return f"{self.ontology_source}-{'example' if self.example else 'plain'}-{'skills' if self.claude_skills else 'bare'}"

    def data(self) -> dict[str, Any]:
        """The data copier renders with."""
        return {
            "project_name": PROJECT_NAME,
            "ontology_source": self.ontology_source,
            "example": self.example,
            "claude_skills": self.claude_skills,
            "addon_path": str(ADDON),
        }


EVERY = [Answers(*combination) for combination in itertools.product(("python", "file"), (True, False), (True, False))]
"""Every combination of ontology_source, example and claude_skills."""


def template_copy(destination: Path) -> Path:
    """A plain copy of the template (copier.yml and template/) at `destination`, rendered as the files stand."""
    shutil.rmtree(destination, ignore_errors=True)
    destination.mkdir(parents=True)
    shutil.copy2(ROOT / "copier.yml", destination / "copier.yml")
    shutil.copytree(ROOT / "template", destination / "template")
    return destination


def render(source: Path, destination: Path, data: dict[str, Any], vcs_ref: str | None = None) -> Path:
    """The project rendered from the template at `source` into `destination` with `data`."""
    run_copy(str(source), destination, data=data, defaults=True, overwrite=True, quiet=True, vcs_ref=vcs_ref)
    return destination


def uv() -> str:
    """The uv executable: the uv running these tests, else the uv on the PATH."""
    found = os.environ.get("UV") or shutil.which("uv")
    if found is None:
        raise AssertionError("no uv executable: run the tests with uv run, or put uv on the PATH")
    return found


def run(arguments: list[str], cwd: Path) -> str:
    """The output of `arguments` run in `cwd`, outside this test environment's virtual environment; a failure fails the test."""
    environment = {key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"}
    done = subprocess.run(arguments, cwd=cwd, env=environment, capture_output=True, text=True, check=False)
    assert done.returncode == 0, f"{' '.join(arguments)} failed in {cwd}:\n{done.stdout}\n{done.stderr}"
    return done.stdout


class Projects:
    """The rendered projects of a test session, each rendered and synced once."""

    def __init__(self, root: Path) -> None:
        shutil.rmtree(root, ignore_errors=True)
        self.root = root
        self.source = template_copy(root / "source")
        self._rendered: set[Answers] = set()
        self._synced: set[Answers] = set()

    def rendered(self, answers: Answers) -> Path:
        """The project of `answers`, rendered."""
        destination = self.root / answers.slug
        if answers not in self._rendered:
            render(self.source, destination, answers.data())
            self._rendered.add(answers)
        return destination

    def synced(self, answers: Answers) -> Path:
        """The project of `answers`, rendered and with its environment synced."""
        project = self.rendered(answers)
        if answers not in self._synced:
            run([uv(), "sync"], project)
            self._synced.add(answers)
        return project
