# fastapi-semantic-mcp-creator

A [Copier](https://copier.readthedocs.io/) template for FastAPI applications whose MCP tools carry semantic annotations from [fastmcp-semantic](https://github.com/jangrau13/fastmcp-semantic), with the ontology in [Owlready2](https://owlready2.readthedocs.io/). Each tool publishes, in its `_meta`, the ontology class it acts on, its precondition as a SHACL shape, and the shapes of its input and output, so an MCP client can tell which tool fits an object and whether a call is allowed before making it.

## Use

```
uvx copier copy gh:jangrau13/fastapi-semantic-mcp-creator my-app
cd my-app
uv sync
uv run pytest
uv run fastapi dev
```

Inside a generated project, `uvx copier update` pulls a later tag of the template and keeps the answers in `.copier-answers.yml`. The template runs no tasks, so no answer needs `--trust`.

## Questions

| Key | Default | Effect |
|---|---|---|
| `project_name` | `my-app` | distribution name and README title |
| `package` | `project_name` in snake case | `src/<package>/` |
| `description` | a sentence on semantic MCP tools | README, FastAPI description |
| `namespace` | `https://<package>.example/terms#` | IRI namespace of the tool terms |
| `ontology_source` | `python` | `python`: classes in `semantic/ontology.py`; `file`: `semantic/<package>.ttl`, package data loaded with Owlready2 |
| `ontology_iri` | `https://<package>.example/onto#` | the ontology's base IRI |
| `example` | `true` | a help desk domain with five tools, a SQL store and their tests, else a single read-only tool |
| `claude_skills` | `true` | `CLAUDE.md` and the skills in `.claude/skills/` |
| `ci` | `github` | `.github/workflows/ci.yml` or nothing |

## Generated project

The layout follows FastAPI's [Bigger Applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/) guide, with a `domain/` subpackage for the services and a `semantic/` subpackage beside `routers/`. Routers and semantic tools both call the services, which hold the business rules. The MCP server is FastAPI's own (`app.mcp()`, see the [FastAPI MCP tutorial](https://fastapi.tiangolo.com/tutorial/mcp/)), with the tools registered through fastmcp-semantic.

Every generated project mounts a read-only SPARQL endpoint at `/sparql` over its data, in the ontology's terms, with the ontology in a named graph, through fastmcp-semantic's `semantic.sparql()`; `semantic/sources.py` lists what it serves. The example keeps its tickets in a SQL database through SQLModel: `DATABASE_URL` picks it, a SQLite file by default and Postgres by a `postgresql+psycopg://` URL, and the tables are made with `create_all` at first use, without migrations.

The generated tests cover the services, the stores, the REST routes through `TestClient`, the registry each tool publishes, the tools through MCP requests over HTTP as protocol revision 2026-07-28 sends them, and the SPARQL endpoint. They run on SQLite, and on Postgres when `TEST_DATABASE_URL` names it, as the generated CI does with a Postgres service container.

## Agent skills

FastAPI and FastMCP publish their own agent skills, which the generated project installs and references:

```
uvx library-skills install --skill fastapi --yes --claude
npx skills add https://gofastmcp.com --skill fastmcp-server
```

See FastAPI's [development with AI](https://fastapi.tiangolo.com/ai-development/) page and FastMCP's [documentation](https://gofastmcp.com), whose [llms.txt](https://gofastmcp.com/llms.txt) indexes it for agents. The template adds skills for what those lack: `semantic-app` (from a domain description to a running application, with `structure.md` on the layout and `semantics.md` on how the semantics join it), `ontology`, `semantic-tool` and `registry-check`.

## Developing the template

```
uv sync
uv run pytest
```

The tests render every combination of `ontology_source`, `example` and `claude_skills` into `tmp/`, run `uv sync` and `uv run pytest` in each project, compare the example's registry with `tests/registry/`, ask the example's `/sparql` for its tickets, check the skills' frontmatter and the paths they name, and run `copier update` between two tags of a scratch copy of the template. They take fastmcp-semantic from a local checkout at `../fastmcp-semantic`, or from the path in `FASTMCP_SEMANTIC_PATH`, through the hidden answer `addon_path`; without it a generated project takes the add-on from its repository at tag `v0.2.0`. With `TEST_DATABASE_URL` set, the projects' tests run on that Postgres database; CI sets it to a Postgres service container.

## Licence

MIT, see [LICENSE](LICENSE).
