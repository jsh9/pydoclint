from __future__ import annotations

import re
from doctest import DocTestParser

from docstring_parser import ParseError
from docstring_parser.numpydoc import DEFAULT_SECTIONS

from pydoclint.utils.doc import Doc

_SPHINX_KEYWORDS = (
    ':param ',
    ':type ',
    ':raises ',
    ':return:',
    ':rtype:',
    ':yield:',
    ':ytype:',
)

_GOOGLE_KEYWORDS = (
    'Args:',
    'Returns:',
    'Yields:',
    'Raises:',
    'Examples:',
    'Notes:',
)

_ALLOWED_NUMPY_SECTION_NAMES = frozenset(
    section.title for section in DEFAULT_SECTIONS
)

# Match numpydoc section blocks: any non-empty title line followed by 3+
# dashes. Colon-suffixed Google-style headings are intentionally ignored.
_NUMPY_SECTION_HEADER_PATTERN = re.compile(
    r'^\s*(?![^\n]*:\s*$)(\S[^\n]*?)\s*\n\s*-{3,}\s*$',
    re.MULTILINE,
)


def _containsNumpyStylePattern(docstring: str) -> bool:
    # Check if docstring contains numpy-style section headers with dashes.
    #
    # Looks for patterns like:
    # Returns
    # -------
    #
    # Args:
    # -----
    #
    # Examples
    # --------

    # Pattern to match section headers followed by dashes on the next line
    # Matches common numpy docstring sections followed by 3+ dashes
    sections = (
        r'Args?|Arguments?|Parameters?|Param|Returns?|Return|Yields?|Yield|'
        r'Raises?|Raise|Examples?|Example|Notes?|Note|See Also|References?|'
        r'Reference'
    )
    pattern = rf'^\s*({sections})\s*:?\s*\n\s*-{{3,}}\s*$'
    return bool(re.search(pattern, docstring, re.MULTILINE | re.IGNORECASE))


def _containsSphinxStylePattern(docstring: str) -> bool:
    """
    Check if docstring contains Sphinx-style field lists at base indentation.

    Only lines that have the same leading indentation as the docstring
    definition (i.e., the opening triple quotes) count as valid Sphinx
    directives. Lines with more or fewer leading spaces are ignored.
    """
    leadingIndent = _detectDocstringIndent(docstring)
    for line in docstring.splitlines():
        stripped = line.lstrip()
        if stripped == '':
            continue

        currentIndent = len(line) - len(stripped)
        if currentIndent != leadingIndent:
            continue

        for keyword in _SPHINX_KEYWORDS:
            if stripped.startswith(keyword):
                return True

    return False


def _containsGoogleStylePattern(docstring: str) -> bool:
    """
    Check if docstring contains Google-style section headers at base indent.
    """
    leadingIndent = _detectDocstringIndent(docstring)
    for line in docstring.splitlines():
        stripped = line.lstrip()
        if stripped == '':
            continue

        currentIndent = len(line) - len(stripped)
        if currentIndent != leadingIndent:
            continue

        for keyword in _GOOGLE_KEYWORDS:
            if stripped.startswith(keyword):
                return True

    return False


def _detectDocstringIndent(docstring: str) -> int:
    """
    Detect the leading indentation level of a docstring.

    This approximates the column where the opening triple quotes are placed by
    measuring the smallest indentation across non-empty lines.
    """
    indent: int | None = None
    for line in docstring.splitlines():
        stripped = line.lstrip()
        if stripped == '':
            continue

        currentIndent = len(line) - len(stripped)
        if indent is None or currentIndent < indent:
            indent = currentIndent

    return 0 if indent is None else indent


def parseDocstring(
        docstring: str,
        userSpecifiedStyle: str,
) -> tuple[Doc, ParseError | None, bool]:
    """
    Parse docstring in all 3 docstring styles and return the one that is parsed
    with the most likely style.
    """
    isLikelyNumpy: bool = _containsNumpyStylePattern(docstring)
    isLikelyGoogle: bool = _containsGoogleStylePattern(docstring)
    isLikelySphinx: bool = _containsSphinxStylePattern(docstring)

    if isLikelyNumpy:
        # Numpy-style headers with dashes are strong indicators; ignore other
        # potential matches when they appear alongside them.
        isLikelyGoogle = False
        isLikelySphinx = False

    likelyStyles = {
        'numpy': isLikelyNumpy,
        'google': isLikelyGoogle,
        'sphinx': isLikelySphinx,
    }
    matchedStyles = [
        style for style, matched in likelyStyles.items() if matched
    ]

    styleMismatch: bool

    if len(matchedStyles) == 1:
        detectedStyle = matchedStyles[0]
        if detectedStyle == userSpecifiedStyle:
            doc, exc = parseDocstringInGivenStyle(docstring, detectedStyle)
            # The Google parser raises hard errors when sections are malformed,
            # which is a strong signal the docstring is effectively written in
            # a different style. Numpy/Sphinx parsers are more permissive, so
            # we surface only the parsing error (DOC001) without flagging a
            # style mismatch in those cases.
            styleMismatch = exc is not None and detectedStyle == 'google'
            return doc, exc, styleMismatch

        doc, exc = parseDocstringInGivenStyle(docstring, detectedStyle)
        styleMismatch = True
        return doc, exc, styleMismatch

    if len(matchedStyles) == 0:
        doc, exc = parseDocstringInGivenStyle(docstring, userSpecifiedStyle)
        styleMismatch = False
        return doc, exc, styleMismatch

    doc, exc = parseDocstringInGivenStyle(docstring, userSpecifiedStyle)
    styleMismatch = True
    return doc, exc, styleMismatch


def parseDocstringInGivenStyle(
        docstring: str,
        style: str,
) -> tuple[Doc, ParseError | None]:
    """Parse the docstring and return the content of the doc."""
    exception: ParseError | None = None
    try:
        if style == 'numpy':
            _validateNumpySectionHeaders(docstring)

        doc: Doc = Doc(docstring=docstring, style=style)
        _validateParsedDoc(doc)
    except ParseError as exc:
        doc = Doc(docstring='', style=style)
        exception = exc

    return doc, exception


def _validateParsedDoc(doc: Doc) -> None:
    """
    Validate parser output before pydoclint converts it into internal args.
    """
    for param in doc.parsed.params:
        if not param.arg_name:
            raise ParseError('Parsed docstring parameter has an empty name')

    for attr in doc.parsed.attrs:
        if not attr.arg_name:
            raise ParseError('Parsed docstring attribute has an empty name')


def _withoutDoctestOutput(docstring: str) -> str:
    """Hide expected output only for the NumPy section check."""
    if '>>>' not in docstring:
        return docstring

    try:
        examples = DocTestParser().get_examples(docstring)
    except ValueError:
        # A malformed example should not disable section validation.
        return docstring

    lines = docstring.split('\n')
    for example in examples:
        # The parser drops a trailing empty continuation from example.source.
        # Count the original prompt lines to locate the expected output.
        start = example.lineno + 1
        while start < len(lines) and lines[start].lstrip(' \t').startswith(
            '...'
        ):
            start += 1

        for index in range(start, start + example.want.count('\n')):
            # Keep a nonblank line so a later rule cannot underline the
            # prompt. The header pattern ignores colon-terminated lines.
            lines[index] = 'Doctest output:'

    return '\n'.join(lines)


def _validateNumpySectionHeaders(docstring: str) -> None:
    """
    Reject unsupported numpy-style section headers before parser fallback.
    """
    docstring = _withoutDoctestOutput(docstring)
    unsupportedSectionNames: list[str] = []
    for match in _NUMPY_SECTION_HEADER_PATTERN.finditer(docstring):
        sectionName = match.group(1)
        if (
            sectionName not in _ALLOWED_NUMPY_SECTION_NAMES
            and sectionName not in unsupportedSectionNames
        ):
            unsupportedSectionNames.append(sectionName)

    if len(unsupportedSectionNames) == 1:
        raise ParseError(
            f'Unsupported numpy docstring section: '
            f'"{unsupportedSectionNames[0]}"'
        )

    if len(unsupportedSectionNames) > 1:
        sectionNames = ', '.join(
            f'"{sectionName}"' for sectionName in unsupportedSectionNames
        )
        raise ParseError(
            f'Unsupported numpy docstring sections: {sectionNames}'
        )
