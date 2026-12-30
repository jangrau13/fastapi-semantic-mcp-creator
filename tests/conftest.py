import pytest

from tests.projects import TMP, Projects


@pytest.fixture(scope="session")
def projects() -> Projects:
    """The session's rendered projects, under tmp/projects/."""
    return Projects(TMP / "projects")
