from __future__ import annotations

import ast
import re
import tokenize
from io import StringIO
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from pydoclint.utils.ast_types import ClassOrFunctionDef

ALLOWED_NOQA_LOCATIONS = {'definition', 'docstring'}

# Native mode reads the codes of a noqa comment by the same rule as flake8:
# they come right after the colon, separated by commas or whitespace, and the
# list ends at the first thing that is not a code. The list can also have codes
# of other linters, so the pattern accepts them too. As in flake8's pattern,
# the separator is optional: codes without one, such as `DOC101DOC103`, stay in
# the list as a single item, which is not a DOC code.
NOQA_CODE_LIST_REGEX_PATTERN = re.compile(
    r'(?:[A-Z]+[0-9]+[,\s]*)+', flags=re.IGNORECASE
)
NOQA_CODE_SEPARATOR_REGEX_PATTERN = re.compile(r'[,\s]+')

# Meant for `fullmatch()` on one item of the list. A code with fewer than three
# digits stands for every code that starts with it.
DOC_CODE_REGEX_PATTERN = re.compile(r'DOC[0-9]{1,3}', flags=re.IGNORECASE)


def parseNoqaComment(comment: str) -> set[str]:
    """
    Extract DOCxxx violation codes from a ``# noqa`` style comment.

    The codes must come right after the colon, separated by commas or
    whitespace. The list ends at the first thing that is not a code, as in
    flake8.

    Some things are different from flake8 on purpose:

    - A comment without a list of codes, such as ``# noqa`` or
      ``# noqa: see DOC101``, suppresses nothing. In flake8, it suppresses
      everything.
    - Codes may be lowercase.
    - Any whitespace is allowed before and after the colon.
    - Native mode reads the first ``# noqa`` (in any letter case), as flake8
      does. If a comment has none, native mode reads the first other word
      ``noqa``, as in ``#noqa: DOC101`` and ``# reason noqa: DOC101``. flake8
      reads nothing from such comments.
    - ``noqa`` must be a whole word. flake8 takes ``# noqas`` and
      ``# noqa_reason`` for a bare ``# noqa``. Native mode skips them and reads
      a later ``noqa``, if there is one.

    Parameters
    ----------
    comment : str
        The raw comment text, including the leading ``#``.

    Returns
    -------
    set[str]
        A set of uppercase DOC error codes listed in the comment.
    """
    noqaMatch = re.search(
        r'# noqa\b', comment, flags=re.IGNORECASE
    ) or re.search(r'\bnoqa\b', comment, flags=re.IGNORECASE)
    if noqaMatch is None:
        return set()

    remainder = comment[noqaMatch.end() :]
    remainder = remainder.lstrip()
    if not remainder.startswith(':'):
        return set()

    codeList = NOQA_CODE_LIST_REGEX_PATTERN.match(remainder[1:].lstrip())
    if codeList is None:
        return set()

    return {
        item.upper()
        for item in NOQA_CODE_SEPARATOR_REGEX_PATTERN.split(codeList.group(0))
        if DOC_CODE_REGEX_PATTERN.fullmatch(item)
    }


def collectNoqaCodesByLine(src: str) -> dict[int, set[str]]:
    """
    Collect DOC codes from ``# noqa`` comments for each source line.

    Parameters
    ----------
    src : str
        The source code to tokenize.

    Returns
    -------
    dict[int, set[str]]
        Mapping from line numbers to the DOC codes declared on that line.
    """
    codesByLine: dict[int, set[str]] = {}
    reader = StringIO(src).readline

    for token in tokenize.generate_tokens(reader):
        if token.type != tokenize.COMMENT:
            continue

        codes = parseNoqaComment(token.string)
        if not codes:
            continue

        codesByLine.setdefault(token.start[0], set()).update(codes)

    return codesByLine


def collectNativeNoqaSuppression(
        *,
        tree: ast.AST,
        codesByLine: dict[int, set[str]],
        location: str,
) -> dict[int, set[str]]:
    """
    Determine which DOC codes are suppressed for each definition line.

    Parameters
    ----------
    tree : ast.AST
        Parsed syntax tree of the file.
    codesByLine : dict[int, set[str]]
        Mapping from line numbers to the DOC codes provided by comments.
    location : str
        Where the NOQA comments are expected. Either ``definition`` or
        ``docstring``.

    Returns
    -------
    dict[int, set[str]]
        Mapping from definition line numbers (``node.lineno``) to the set of
        DOC codes suppressed for that definition.

    Raises
    ------
    ValueError
        If ``location`` is not one of ``{"definition", "docstring"}``.
    """
    if location not in ALLOWED_NOQA_LOCATIONS:
        raise ValueError(
            'Invalid native NOQA location; must be "definition" or "docstring"'
        )

    definitionLineToCodes: dict[int, set[str]] = {}

    for node in _iterDocstringOwners(tree):
        suppressionLine = (
            node.lineno
            if location == 'definition'
            else _getDocstringEndLine(node)
        )
        if suppressionLine is None:
            continue

        codes = codesByLine.get(suppressionLine)
        if not codes:
            continue

        definitionLineToCodes.setdefault(node.lineno, set()).update(codes)

    return definitionLineToCodes


def codeIsSuppressed(code: str, suppressedCodes: set[str]) -> bool:
    """
    Return True if ``code`` is suppressed by the provided ``suppressedCodes``.
    """
    return any(code.startswith(suppressed) for suppressed in suppressedCodes)


def _iterDocstringOwners(tree: ast.AST) -> Iterable[ClassOrFunctionDef]:
    """Yield all AST nodes that can own docstrings."""
    for node in ast.walk(tree):
        if isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        ):
            yield node


def _getDocstringEndLine(node: ast.AST) -> int | None:
    """Return the line number where the docstring ends, if present."""
    body = getattr(node, 'body', [])
    if not body:
        return None

    firstStmt = body[0]
    if not isinstance(firstStmt, ast.Expr):
        return None

    value = firstStmt.value

    if isinstance(value, ast.Constant) and isinstance(value.value, str):
        return getattr(firstStmt, 'end_lineno', firstStmt.lineno)

    if hasattr(value, 's') and isinstance(value.s, str):
        return getattr(firstStmt, 'end_lineno', firstStmt.lineno)

    return None
