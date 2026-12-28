"""Package metadata that users, type checkers, PyPI and the MCP registry rely on."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import isoline

ROOT = Path(__file__).parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")


def _project() -> dict:
    tomllib = pytest.importorskip("tomllib")
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]


def test_type_information_is_shipped() -> None:
    assert (Path(isoline.__file__).parent / "py.typed").exists()
    assert "Typing :: Typed" in _project()["classifiers"]


def test_mcp_registry_manifest_matches_the_package() -> None:
    server = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    (package,) = server["packages"]
    assert server["version"] == package["version"] == isoline.__version__
    assert package["identifier"] == _project()["name"]
    assert len(server["description"]) <= 100  # registry limit
    # The registry looks for this exact token in the README published on PyPI.
    assert re.search(rf"mcp-name: {re.escape(server['name'])}\s", README)
    # uvx installs the package without extras, so the manifest must add the same MCP range.
    (mcp_range,) = _project()["optional-dependencies"]["mcp"]
    assert [a["value"] for a in package["runtimeArguments"]] == [mcp_range]


def test_readme_links_work_on_pypi() -> None:
    """PyPI does not resolve repository-relative links; only absolute URLs and anchors work."""
    links = re.findall(r"\]\(([^)]+)\)", README) + re.findall(r'(?:href|src|srcset)="([^"]+)"', README)
    relative = [link for link in links if not link.startswith(("https://", "#"))]
    assert not relative, f"links that break on the PyPI page: {relative}"
