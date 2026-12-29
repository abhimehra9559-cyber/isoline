"""The Python examples in docs/guides must run as printed."""

from __future__ import annotations

import re
from pathlib import Path
from unittest.mock import patch

import pytest

from examples.make_sample_assets import synthetic
from isoline.core.engines.health import HealthEngine

ROOT = Path(__file__).parents[1]
GUIDES = sorted((ROOT / "docs" / "guides").glob("*.md"))
EXAMPLES = [
    pytest.param(code, id=f"{path.stem}-{n}")
    for path in GUIDES
    for n, code in enumerate(re.findall(r"```python\n(.*?)```", path.read_text(encoding="utf-8"), re.S), 1)
]


@pytest.mark.parametrize("code", EXAMPLES)
def test_guide_example_runs(code: str, capsys: pytest.CaptureFixture[str]) -> None:
    with patch("isoline.core.scanner.load_financials", return_value=synthetic()):
        exec(compile(code, "guide", "exec"), {})  # noqa: S102 - our own documentation
    assert capsys.readouterr().out.strip()


def test_altman_worked_example_matches_the_engine() -> None:
    page = (ROOT / "docs" / "guides" / "altman-z-score-python.md").read_text(encoding="utf-8")
    shown = re.search(r"\| \*\*Z″\*\* \| \| \| \*\*([\d.]+)\*\* \|", page)
    z = HealthEngine().run(synthetic()).altman_z
    assert shown and z is not None and f"{z:.2f}" == shown.group(1)


def test_every_guide_is_in_the_navigation_with_a_search_description() -> None:
    nav = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    assert GUIDES
    for path in GUIDES:
        assert f"guides/{path.name}" in nav
        assert re.match(r"---\ntitle: .+\ndescription: .+\n---\n", path.read_text(encoding="utf-8")), path.name
