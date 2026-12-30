"""The scripts and lab files the tutorials publish must keep loading and matching the pages."""

from pathlib import Path

import pytest

from sonare.automation import check

DOCS = Path(__file__).parent.parent / 'docs'
EN = DOCS / 'assets' / 'tutorials'
PT = DOCS / 'pt-BR' / 'assets' / 'tutorials'
SCRIPTS = sorted((EN / 'scripts').glob('*.json')) + sorted((PT / 'scripts').glob('*.json'))
LAB = sorted((EN / 'lab-files').iterdir())


def test_tutorials_publish_scripts_in_both_languages() -> None:
    english = {p.name for p in (EN / 'scripts').glob('*.json')}
    assert english
    assert english == {p.name for p in (PT / 'scripts').glob('*.json')}


@pytest.mark.parametrize('path', SCRIPTS, ids=lambda p: str(p.relative_to(DOCS)))
def test_published_script_imports_and_validates(path: Path) -> None:
    script, _ = check.load(path.read_text(encoding='utf-8'))
    assert check.validate(script) == ()


@pytest.mark.parametrize('page', ['tutorials/lab.md', 'pt-BR/tutorials/lab.md'])
def test_lab_page_shows_the_downloadable_files(page: str) -> None:
    text = (DOCS / page).read_text(encoding='utf-8')
    for file in LAB:
        assert file.read_text(encoding='utf-8') in text, file.name
