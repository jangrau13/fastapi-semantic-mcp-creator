"""Every combination of answers renders a project whose own tests pass."""

import json
import tomllib
import zipfile

import pytest

from tests.projects import ADDON, EVERY, ONTOLOGY_IRI, PACKAGE, PROJECT_NAME, Answers, Projects, render, run, uv

SELECT = f"""
import os
os.makedirs("tmp", exist_ok=True)
if os.path.exists("tmp/sparql.db"):
    os.remove("tmp/sparql.db")
os.environ["DATABASE_URL"] = "sqlite:///tmp/sparql.db"
from fastapi.testclient import TestClient
from {PACKAGE}.main import app
client = TestClient(app)
client.post("/tickets", json={{"title": "printer jams", "priority": "high"}}).raise_for_status()
query = "SELECT ?title ?status ?priority WHERE {{ ?t a <{ONTOLOGY_IRI}Ticket> ; <http://www.w3.org/2000/01/rdf-schema#label> ?title ; <{ONTOLOGY_IRI}status> ?status ; <{ONTOLOGY_IRI}priority> ?priority }}"
print(client.get("/sparql", params={{"query": query}}, headers={{"Accept": "application/sparql-results+json"}}).text)
"""
"""Opens a ticket through the REST API of a fresh database under the project's tmp/ and prints the endpoint's answer to a SELECT."""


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
    assert (package / "domain" / "sql_store.py").is_file() == answers.example
    assert (project / "tests" / "test_store.py").is_file() == answers.example
    assert (package / "semantic" / "sources.py").is_file()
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
    assert source == {"git": "https://github.com/jangrau13/fastmcp-semantic", "tag": "v0.2.0"}
    assert "addon_path" not in (published / ".copier-answers.yml").read_text()


@pytest.mark.parametrize("source", ["python", "file"])
def test_the_examples_sparql_endpoint_answers_a_select_over_its_tickets(projects: Projects, source: str) -> None:
    project = projects.synced(Answers(source, example=True, claude_skills=False))
    answered = json.loads(run([uv(), "run", "python", "-c", SELECT], project))
    assert [{name: term["value"] for name, term in row.items()} for row in answered["results"]["bindings"]] == [
        {"title": "printer jams", "status": "open", "priority": "high"}
    ]


def test_the_template_refuses_a_package_name_the_registry_takes(projects: Projects) -> None:
    with pytest.raises(ValueError, match="prefix"):
        render(projects.source, projects.root / "refused", {"project_name": PROJECT_NAME, "package": "onto"})
