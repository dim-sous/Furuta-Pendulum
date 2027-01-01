"""The documents are checked here, so keeping them true is not something anyone remembers.

`CLAUDE.md` gives each kind of information one home (`docs/project/decisions.md`, "The common
format"). A path, a test or an incident a document names is followed by someone who trusts it, so
each must exist. `CLAUDE.md`, the one file every session loads,
stays within a line budget. The linter runs here too, so `uv run pytest` is the one gate.
Written from the notes plugin's template (dim-sous/project-notes, `plugin/templates/repo/`), for flat
files in the root and no RunLab command yet. The simulation is not run here.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / "tests"
CLAUDE_MD = ROOT / "CLAUDE.md"
PROJECT_DOCS = ROOT / "docs" / "project"
FAILURES = PROJECT_DOCS / "failures.md"
SKILLS = ROOT / ".claude" / "skills"

#: This project's incident tag: this letter and a number, in square brackets where cited.
TAG = "F"
#: CLAUDE.md's heft budget, in lines. Over budget is not a reason to raise the number.
CLAUDE_MD_BUDGET = 70


def _rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def _documents() -> list[Path]:
    """Every document whose citations are checked: the markdown at the root, the project's own
    under `docs/project/`, the model in `docs/math.md`, and the skills. The incident log is left
    out: an incident names the files as they were when it happened."""
    found = {*ROOT.glob("*.md"), *PROJECT_DOCS.glob("*.md"), *(ROOT / "docs").glob("math.md"),
             *SKILLS.glob("*/SKILL.md")}
    return sorted(found - {FAILURES})


def test_claude_md_stays_within_its_heft_budget() -> None:
    """A sibling's CLAUDE.md grew from 67 to 366 lines in eight weeks with nothing pushing back.
    Over budget: a description goes to the README, a checked rule to its test."""
    lines = len(CLAUDE_MD.read_text().splitlines())
    assert lines <= CLAUDE_MD_BUDGET, (
        f"CLAUDE.md is {lines} lines, over its {CLAUDE_MD_BUDGET}-line budget by "
        f"{lines - CLAUDE_MD_BUDGET}. Move description to the README; keep the rule here.")


_SPAN = re.compile(r"`([^`\n]+)`")
_FENCED = re.compile(r"^```[^\n]*\n(.*?)^```", re.MULTILINE | re.DOTALL)
_LINK = re.compile(r"\]\((<[^>]+>|[^)\s]+)\)")
_TEST = re.compile(r"\b(test_[a-z0-9_]+)\b(\*)?(?!\.py)")
_PLACEHOLDER = re.compile(r"[<>{}*…$]")
_FILE_SUFFIX = re.compile(r"\.[A-Za-z][A-Za-z0-9]*$")
#: What a run writes: on the computer that made it, never in the repository.
_LOCAL = {"results"}
#: Files of project-notes: `how-we-work.md` of CLAUDE.md's table, and the notes' homes of before 2027-01-01, which
#: the older decisions still name as `<folder>/status.md` and alike.
_ELSEWHERE = re.compile(r"^[\w.-]+/(status\.md|log\.md|explained\.html)$|^how-we-work\.md$")


def _code(doc: Path):
    """``doc``'s code: each inline span, and each line of a fenced block. A span right after the
    word "branch" names a branch, not a path, and is left out."""
    text = doc.read_text()
    for match in _SPAN.finditer(text):
        if not text[:match.start()].endswith("branch "):
            yield match.group(1).strip()
    for block in _FENCED.findall(text):
        yield from (line.strip() for line in block.splitlines() if line.strip())


def _cited_paths(doc: Path):
    """The paths ``doc`` cites, as written: in its code and in its links. Of its code, a comment
    after a command is cut off, and a `git` command is left out: its paths are at a commit."""
    for code in _code(doc):
        code = code.split(" #")[0].strip()
        if not code or code.startswith(("git ", "#")):
            continue
        words = [code] if "/" in code.split()[0] else code.split()
        for word in words:
            word = re.sub(r"(::\w+|:\d+(-\d+)?)$", "", word.strip("()[],;'\""))
            if "/" in word and not word.startswith(("~", "/", "http", "-")) \
                    and not _PLACEHOLDER.search(word) and not _ELSEWHERE.match(word):
                yield word
    for target in _LINK.findall(doc.read_text()):
        target = target.strip("<>").split("#")[0]
        if target and not target.startswith(("http", "mailto:")):
            yield target


def test_every_path_a_document_cites_exists() -> None:
    """A path in a document is an instruction to open that file; after a move it sends the reader
    to nothing. A path is read from the repository's root or from the document's own folder.
    Code with a slash is a path here when its first part is in one of the two, or when it ends in
    a file suffix: so a unit such as `€/MWh` is not one, and a file of another repository is
    named in words or by a link, never as code. A run's records live on the computer that made
    them. The incident log may not exist yet: it arrives with the first incident."""
    stale = []
    for doc in _documents():
        for cited in _cited_paths(doc):
            first = cited.split("/")[0]
            roots = (ROOT, doc.parent)
            known = any((root / first).exists() for root in roots)
            if first in _LOCAL or not (known or _FILE_SUFFIX.search(cited)):
                continue
            if any(root / cited == FAILURES for root in roots):
                continue
            if not any((root / cited).exists() for root in roots):
                stale.append(f"{_rel(doc)}: {cited}")
    assert not stale, f"these cite paths that do not exist: {stale}"


def test_every_test_a_document_names_exists() -> None:
    """CLAUDE.md names the test that holds a checked rule, so a renamed test turns the entry into a
    rule nothing checks that still READS as checked. A name is matched whole; one written with a
    star after it (`test_roots_*`) stands for every test whose name begins with it."""
    assert any(_TEST.search(code) for code in _code(CLAUDE_MD)), \
        "CLAUDE.md names no test; it stopped pointing at what holds its rules"
    defined = {name for p in sorted(TESTS.glob("test_*.py"))
               for name in re.findall(r"^\s*def (test_\w+)\(", p.read_text(), re.MULTILINE)}
    missing = sorted({
        f"{_rel(doc)}: {name}{star}" for doc in _documents() for code in _code(doc)
        for name, star in _TEST.findall(code)
        if not (any(d.startswith(name) for d in defined) if star else name in defined)})
    assert not missing, f"these name tests no test file defines: {missing}"


def _incidents(text: str) -> set[str]:
    """The incident tags ``text`` cites: the letter and a number in square brackets, alone or in
    a list."""
    return {label for group in re.findall(rf"\[((?:{TAG}\d+,?\s*)+)\]", text)
            for label in re.findall(rf"{TAG}\d+", group)}


def test_every_incident_cited_is_written_down_and_has_its_rule() -> None:
    """A tag next to a rule is the incident that makes it credible; a tag with nothing behind it
    is a slogan. Both directions hold: every tag cited points at an incident written in the
    incident log, and every incident written there is cited by the rule (CLAUDE.md), the test or
    the skill it produced. Until the first incident the log does not exist, and no tag may be
    cited."""
    rules = _incidents("\n".join(p.read_text() for p in [
        CLAUDE_MD, *sorted(TESTS.glob("test_*.py")), *sorted(SKILLS.glob("*/SKILL.md"))]))
    cited = rules | _incidents("\n".join(p.read_text() for p in _documents()))
    written = (set(re.findall(rf"^## ({TAG}\d+) ", FAILURES.read_text(), re.MULTILINE))
               if FAILURES.exists() else set())
    assert not cited - written, f"{sorted(cited - written)} cited but not in {_rel(FAILURES)}"
    assert not written - rules, (f"{sorted(written - rules)} are written down but no rule, "
                                 f"test or skill cites them")


def test_the_linter_finds_nothing() -> None:
    """ruff over the whole repository, with the rules `pyproject.toml` selects; what git ignores is left
    out, and so is `studies/`, whose scripts stay as they ran. A suppression that suppresses nothing is itself a
    finding (RUF100)."""
    done = subprocess.run([sys.executable, "-m", "ruff", "check", "--no-cache", str(ROOT)],
                          cwd=ROOT, capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stdout + done.stderr
