"""The worked example publishes the stored registry, tool by tool, up to the labels of blank nodes, whichever way its
ontology is declared."""

import json
from pathlib import Path
from typing import Any

import pytest
from rdflib import Graph
from rdflib.compare import isomorphic, to_isomorphic

from tests.projects import NAMESPACE, ONTOLOGY_IRI, PACKAGE, Answers, Projects, run, uv

STORED = Path(__file__).resolve().parent / "registry"
"""A Turtle file per tool, written under the prefixes of `prefixes()`."""

TERMS = "import json; from fastmcp_semantic.terms import SEMANTIC_KEY, SM; print(json.dumps([SEMANTIC_KEY, str(SM)]))"
"""Prints the add-on's `_meta` key and vocabulary namespace, read from the add-on the project runs on."""


def listing(project: Path) -> dict[str, dict[str, Any]]:
    """The tools the project lists, by name."""
    printed = json.loads(run([uv(), "run", "python", "-m", f"{PACKAGE}.semantic.listing", "--json"], project))
    return {tool["name"]: tool for tool in printed["tools"]}


def terms(project: Path) -> tuple[str, str]:
    """The add-on's `_meta` key of semantic metadata and its vocabulary namespace."""
    key, vocabulary = json.loads(run([uv(), "run", "python", "-c", TERMS], project))
    return key, vocabulary


def prefixes(vocabulary: str) -> str:
    return "".join(
        f"@prefix {prefix}: <{namespace}> .\n"
        for prefix, namespace in {
            "sh": "http://www.w3.org/ns/shacl#",
            "xsd": "http://www.w3.org/2001/XMLSchema#",
            "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
            "sm": vocabulary,
            "onto": ONTOLOGY_IRI,
            "t": NAMESPACE,
        }.items()
    )


def same(left: Graph, right: Graph) -> bool:
    return isomorphic(to_isomorphic(left), to_isomorphic(right))


@pytest.mark.parametrize("source", ["python", "file"])
def test_the_example_publishes_the_stored_registry(projects: Projects, source: str) -> None:
    project = projects.synced(Answers(source, example=True, claude_skills=True))
    tools = listing(project)
    key, vocabulary = terms(project)
    assert sorted(tools) == sorted(path.stem for path in STORED.glob("*.ttl"))
    for name, tool in tools.items():
        served = Graph().parse(data=json.dumps(tool["_meta"][key]), format="json-ld")
        stored = Graph().parse(data=prefixes(vocabulary) + (STORED / f"{name}.ttl").read_text(), format="turtle")
        assert same(served, stored), f"{name} publishes:\n{served.serialize(format='turtle')}"
