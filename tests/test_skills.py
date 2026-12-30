"""The rendered skills: every SKILL.md has its frontmatter, and every path a skill's files name exists in the project."""

import re
from pathlib import Path

import pytest
import yaml

from tests.projects import EVERY, Answers, Projects

WITH_SKILLS = [answers for answers in EVERY if answers.claude_skills]
SKILLS = ("semantic-app", "ontology", "semantic-tool", "registry-check")

CODE = re.compile(r"`([^`\s]+)`")
LINK = re.compile(r"\]\(([^)\s]+)\)")
SUFFIXES = (".py", ".md", ".ttl", ".toml", ".yml")
FOLDERS = ("src/", "tests/", ".claude/", ".github/")


def frontmatter(skill: Path) -> dict[str, object]:
    """The YAML between the opening and the closing `---` of a SKILL.md."""
    text = skill.read_text()
    assert text.startswith("---\n"), f"{skill} opens with no frontmatter"
    found = yaml.safe_load(text.split("---\n", 2)[1])
    assert isinstance(found, dict), f"{skill} has no frontmatter mapping"
    return found


def named_paths(text: str) -> list[str]:
    """The project paths a skill file names in code spans: spans under a project folder or with a file suffix, without a
    placeholder."""
    spans = CODE.findall(text)
    return [span.rstrip("/") for span in spans if (span.startswith(FOLDERS) or span.endswith(SUFFIXES)) and "<" not in span]


def linked_paths(text: str) -> list[str]:
    """The files a skill file links to, relative to it."""
    return [target.split("#", 1)[0] for target in LINK.findall(text) if "://" not in target and not target.startswith("#")]


@pytest.mark.parametrize("answers", WITH_SKILLS, ids=lambda a: a.slug)
def test_every_skill_has_its_name_and_a_description(projects: Projects, answers: Answers) -> None:
    skills = projects.rendered(answers) / ".claude" / "skills"
    assert sorted(path.name for path in skills.iterdir()) == sorted(SKILLS)
    for name in SKILLS:
        found = frontmatter(skills / name / "SKILL.md")
        assert found.get("name") == name
        assert isinstance(found.get("description"), str) and found["description"]


@pytest.mark.parametrize("answers", WITH_SKILLS, ids=lambda a: a.slug)
def test_every_path_a_skill_names_exists(projects: Projects, answers: Answers) -> None:
    project = projects.rendered(answers)
    for document in (project / ".claude" / "skills").rglob("*.md"):
        text = document.read_text()
        for path in named_paths(text):
            assert (project / path).exists(), f"{document.relative_to(project)} names {path}, which does not exist"
        for path in linked_paths(text):
            assert (document.parent / path).exists(), f"{document.relative_to(project)} links {path}, which does not exist"
