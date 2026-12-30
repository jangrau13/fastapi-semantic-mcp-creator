"""Every combination of answers renders a project whose own tests pass."""

import tomllib
import zipfile

import pytest

from tests.projects import ADDON, EVERY, PACKAGE, PROJECT_NAME, Answers, Projects, render, run, uv


@pytest.mark.parametrize("answers", EVERY, ids=lambda a: a.slug)
def test_the_rendered_projects_tests_pass(projects: Projects, answers: Answers) -> None:
    project = projects.synced(answers)
    run([uv(), "run", "pytest", "-q", "-p", "no:cacheprovider"], project)


@pytest.mark.parametrize("answers", EVERY, ids=lambda a: a.slug)
def test_the_rendered_project_has_the_files_of_its_answers(projects: Projects, answers: Answers) -> None:
    project = projects.rendered(answers)
    package = project / "src" / PACKAGE
    assert (package / "semantic" / f"{PACKAGE}.ttl").is_file() == (answers.ontology_source == "file")
    assert not (project / "ontology").exists()
    assert (package / "routers" / "tickets.py").is_file() == answers.example
    assert (package / "routers" / "about.py").is_file() == (not answers.example)
    assert (package / "domain" / "store.py").is_file() == answers.example
    assert (project / "CLAUDE.md").is_file() == answers.claude_skills
    assert (project / ".claude").is_dir() == answers.claude_skills
    assert (project / ".github" / "workflows" / "ci.yml").is_file()
    assert not list(project.rglob("*.jinja"))
    source = tomllib.loads((project / "pyproject.toml").read_text())["tool"]["uv"]["sources"]["fastmcp-semantic"]
    assert source == {"path": str(ADDON), "editable": True}


def test_the_wheel_of_a_project_with_a_turtle_ontology_carries_the_turtle_file(projects: Projects) -> None:
    project = projects.rendered(Answers("file", example=True, claude_skills=False))
    dist = project / "dist"
    run([uv(), "build", "--wheel", "--out-dir", str(dist)], project)
    wheels = list(dist.glob("*.whl"))
    assert len(wheels) == 1, wheels
    with zipfile.ZipFile(wheels[0]) as wheel:
        assert f"{PACKAGE}/semantic/{PACKAGE}.ttl" in wheel.namelist()


def test_the_add_on_comes_from_its_repository_unless_a_local_checkout_is_given(projects: Projects) -> None:
    published = render(projects.source, projects.root / "published", {"project_name": PROJECT_NAME})
    source = tomllib.loads((published / "pyproject.toml").read_text())["tool"]["uv"]["sources"]["fastmcp-semantic"]
    assert source == {"git": "https://github.com/jangrau13/fastmcp-semantic", "tag": "v0.1.0"}
    assert "addon_path" not in (published / ".copier-answers.yml").read_text()


def test_the_template_refuses_a_package_name_the_registry_takes(projects: Projects) -> None:
    with pytest.raises(ValueError, match="prefix"):
        render(projects.source, projects.root / "refused", {"project_name": PROJECT_NAME, "package": "onto"})
