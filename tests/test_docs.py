"""Keeps the Markdown files true to the code. The rules are in docs/README.md."""

import ast
import doctest
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
MODULES = sorted(path for path in (ROOT / "tilebench").glob("*.py") if path.name != "__init__.py")
REFERENCE = ROOT / "docs" / "reference"
PAGES = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md")), *sorted((ROOT / "specs").rglob("*.md"))]
FENCED = re.compile(r"^```.*?^```$", re.MULTILINE | re.DOTALL)


def name(path):
    return str(path.relative_to(ROOT))


def signatures(body, prefix="", in_class=False):
    """The heading that each class and function needs, including nested ones."""
    for node in body:
        if isinstance(node, ast.ClassDef):
            yield f"class {prefix}{node.name}"
            yield from signatures(node.body, f"{prefix}{node.name}.", in_class=True)
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            arguments = ast.unparse(node.args)
            if in_class:
                arguments = re.sub(r"^self(, )?", "", arguments)
            yield f"{prefix}{node.name}({arguments})"
            yield from signatures(node.body, f"{prefix}{node.name}.")


def constants(body):
    """Every module-level name and its value, as written in the code."""
    found = {}
    for node in body:
        if isinstance(node, ast.Assign):
            (target,) = node.targets
            several = isinstance(target, ast.Tuple)
            pairs = zip(target.elts, node.value.elts, strict=True) if several else [(target, node.value)]
            found |= {ast.unparse(key): ast.unparse(value) for key, value in pairs}
    return found


def documented_constants(text):
    table = re.search(r"^\| Constant \| Value \|.*\n\|[-|]+\|\n((?:\|.*\n)+)", text, re.MULTILINE)
    rows = re.findall(r"^\| `(\w+)` \| `(.+?)` \|", table[1], re.MULTILINE) if table else []
    return {key: ast.unparse(ast.parse(value)) for key, value in rows}


@pytest.mark.parametrize("module", MODULES, ids=name)
def test_the_reference_matches_the_code(module):
    code = ast.parse(module.read_text())
    text = (REFERENCE / f"{module.stem}.md").read_text()
    assert sorted(re.findall(r"^### `(.+)`$", text, re.MULTILINE)) == sorted(signatures(code.body))
    assert documented_constants(text) == constants(code.body)


def test_every_reference_page_has_its_code():
    assert {page.stem for page in REFERENCE.glob("*.md")} == {module.stem for module in MODULES}


@pytest.mark.parametrize("page", [page for page in PAGES if ">>> " in page.read_text()], ids=name)
def test_the_examples_print_what_the_page_says(page):
    examples = "\n".join(re.findall(r"^```python\n(.*?)^```$", page.read_text(), re.MULTILINE | re.DOTALL))
    test = doctest.DocTestParser().get_doctest(examples, {}, name(page), name(page), 0)
    assert test.examples
    report = []
    doctest.DocTestRunner(verbose=False).run(test, out=report.append)
    assert not report, "".join(report)


def anchors(page):
    """The name GitHub gives each heading: lower case, no punctuation, dashes for spaces."""
    headings = re.findall(r"^#+ (.+)$", FENCED.sub("", page.read_text()), re.MULTILINE)
    return {re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-") for heading in headings}


@pytest.mark.parametrize("page", PAGES, ids=name)
def test_links_lead_somewhere(page):
    broken = []
    for link in re.findall(r"\]\(([^)\s]+)\)", FENCED.sub("", page.read_text())):
        if link.startswith(("http://", "https://")):
            continue
        path, _, anchor = link.partition("#")
        target = page.parent / path if path else page
        if not target.exists() or (anchor and anchor not in anchors(target)):
            broken.append(link)
    assert not broken
