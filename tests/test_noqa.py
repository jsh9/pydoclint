import string
from textwrap import dedent

import pytest

from pydoclint.utils.noqa import (
    DOC_CODE_REGEX_PATTERN,
    codeIsSuppressed,
    collectNoqaCodesByLine,
    parseNoqaComment,
)
from pydoclint.utils.violation import VIOLATION_CODES, Violation

ALL_CODES: list[str] = [
    Violation(line=0, code=code).fullErrorCode for code in VIOLATION_CODES
]

NON_ASCII_LETTERS: list[str] = [
    '\u00e9',  # Latin small letter e with acute
    '\u0131',  # Turkish dotless i: equal to "I" if a regex ignores case
    '\u0434',  # Cyrillic letter
    '\u05d0',  # Hebrew letter
    '\u0e01',  # Thai letter
    '\u3042',  # Hiragana letter
    '\u4e2d',  # CJK ideograph
    '\uac00',  # Hangul syllable
]


def _findCodes(text: str) -> list[tuple[int, str]]:
    """Return the start position and the text of every match."""
    return [
        (match.start(), match.group(0))
        for match in DOC_CODE_REGEX_PATTERN.finditer(text)
    ]


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        # One to three digits
        ('DOC1', [(0, 'DOC1')]),
        ('DOC10', [(0, 'DOC10')]),
        ('DOC101', [(0, 'DOC101')]),
        ('DOC001', [(0, 'DOC001')]),
        # Any case, and the match keeps the case of the text
        ('doc101', [(0, 'doc101')]),
        ('Doc101', [(0, 'Doc101')]),
        ('dOC101', [(0, 'dOC101')]),
        # Anywhere in the text
        (' DOC101', [(1, 'DOC101')]),
        ('DOC101 ', [(0, 'DOC101')]),
        ('see DOC101 here', [(4, 'DOC101')]),
        ('first line\nDOC101\nlast line', [(11, 'DOC101')]),
        # Every match, in the order of the text, including repeated ones
        ('DOC103, DOC101', [(0, 'DOC103'), (8, 'DOC101')]),
        ('DOC101,DOC101', [(0, 'DOC101'), (7, 'DOC101')]),
        ('DOC1 doc10 DOC101', [(0, 'DOC1'), (5, 'doc10'), (11, 'DOC101')]),
        # Letters after the digits are not part of the match
        ('DOC1xx', [(0, 'DOC1')]),
        ('DOC10x', [(0, 'DOC10')]),
        ('DOC101abc', [(0, 'DOC101')]),
        # Punctuation next to the code is not part of the match
        ('_DOC101_', [(1, 'DOC101')]),
        ('(DOC101)', [(1, 'DOC101')]),
        ('DOC101.5', [(0, 'DOC101')]),
        # Too many digits: must not match the first one, two, or three of them
        ('DOC1010', []),
        ('DOC10101', []),
        ('DOC' + '1' * 50, []),
        ('DOC1010xx', []),
        # An ASCII letter or digit before the code
        ('XDOC101', []),
        ('xDOC1', []),
        ('1DOC101', []),
        ('DOCDOC101', []),
        # Codes without a separator: only the first one counts, because the
        # next one comes right after a digit or letter
        ('DOC101DOC103', [(0, 'DOC101')]),
        ('DOC1xxDOC2xx', [(0, 'DOC1')]),
        ('F401DOC101', []),
        # A rejected candidate must not hide the next code
        ('DOC1010 DOC103', [(8, 'DOC103')]),
        ('XDOC101 DOC103', [(8, 'DOC103')]),
        ('DOC DOC103', [(4, 'DOC103')]),
        # Not a code at all
        ('', []),
        ('DOC', []),
        ('DOCxxx', []),
        ('DOC 101', []),
        ('DOC-101', []),
        ('DOC_101', []),
        ('DO101', []),
        ('D0C101', []),  # a zero instead of the letter "O"
        ('101', []),
        ('F401', []),
    ],
)
def testDocCodePattern(text: str, expected: list[tuple[int, str]]) -> None:
    """
    Ensure DOC_CODE_REGEX_PATTERN finds every code in a text, at the right
    position, and nothing that only looks like a code.
    """
    assert _findCodes(text) == expected


@pytest.mark.parametrize('numDigits', [1, 2, 3])
def testDocCodePattern_oneToThreeDigits(numDigits: int) -> None:
    """
    Ensure "DOC" with one, two, or three digits is a code, whatever the digits.

    With three digits, for example, this tries DOC000, DOC001, ..., DOC999.
    """
    for number in range(10**numDigits):
        code = 'DOC' + str(number).zfill(numDigits)
        assert _findCodes(code) == [(0, code)]


@pytest.mark.parametrize('numDigits', [4, 5])
def testDocCodePattern_fourOrFiveDigits(numDigits: int) -> None:
    """
    Ensure "DOC" with four or five digits is not a code, whatever the digits.

    Finding only a part of it, such as DOC101 in DOC1010, would be wrong too.
    """
    for number in range(10**numDigits):
        text = 'DOC' + str(number).zfill(numDigits)
        assert _findCodes(text) == []


@pytest.mark.parametrize('numDigits', [6, 7, 8, 9, 10, 20, 50, 100, 1000])
def testDocCodePattern_sixOrMoreDigits(numDigits: int) -> None:
    """
    Ensure "DOC" with six or more digits is not a code either.

    There are too many such numbers to try them all, so this only tries the
    ones that repeat a single digit, such as DOC000000 and DOC111111.
    """
    for digit in string.digits:
        text = 'DOC' + digit * numDigits
        assert _findCodes(text) == []


@pytest.mark.parametrize('char', string.printable)
@pytest.mark.parametrize('code', ['DOC1', 'DOC10', 'DOC101'])
def testDocCodePattern_asciiCharBeforeCode(code: str, char: str) -> None:
    """
    Test putting one printable ASCII character directly before a code.

    - A letter or digit makes it something else, so there is no match. For
      example, XDOC101 and 1DOC101 are not pydoclint codes.
    - Any other character doesn't matter, so the code is still found. For
      example, "(DOC101" and ",DOC101" both contain DOC101.
    """
    expected: list[tuple[int, str]]
    expected = [] if char.isalnum() else [(1, code)]
    assert _findCodes(char + code) == expected


@pytest.mark.parametrize('char', string.printable)
@pytest.mark.parametrize('code', ['DOC1', 'DOC10', 'DOC101'])
def testDocCodePattern_asciiCharAfterCode(code: str, char: str) -> None:
    """
    Test putting one printable ASCII character directly after a code.

    - After a code with one or two digits, another digit makes a longer code.
      For example, DOC10 and "1" give DOC101.
    - After a code with three digits, another digit makes it something else, so
      there is no match. For example, DOC101 and "0" give DOC1010.
    - Any other character doesn't matter, so the code is still found. For
      example, "DOC101x" and "DOC101," both contain DOC101.
    """
    expected: list[tuple[int, str]]
    if not char.isdigit():
        expected = [(0, code)]
    elif code == 'DOC101':  # a fourth digit invalidates the code
        expected = []
    else:  # up to three digits form a longer code
        expected = [(0, code + char)]

    assert _findCodes(code + char) == expected


@pytest.mark.parametrize('char', NON_ASCII_LETTERS)
@pytest.mark.parametrize('code', ['DOC1', 'DOC10', 'DOC101'])
def testDocCodePattern_nonAsciiCharNextToCode(code: str, char: str) -> None:
    """
    Test putting a non-ASCII letter directly before a code, directly after it,
    on both sides of it, or between two codes.

    The letter doesn't matter, so every code is still found. For example, with
    "é" as the letter, "éDOC101", "DOC101é", and "éDOC101é" all contain DOC101,
    and "DOC101éDOC103" contains both codes.
    """
    # TODO: Remove this test once native mode follows flake8's rule, and change
    #  the other tests that have non-ASCII text next to a code. Then only
    #  "DOC101é" still works as described here: "éDOC101" has no code, and
    #  "DOC101éDOC103" only has DOC101.
    #  https://github.com/jsh9/pydoclint/pull/360
    assert _findCodes(char + code) == [(1, code)]
    assert _findCodes(code + char) == [(0, code)]
    assert _findCodes(f'{char}{code}{char}') == [(1, code)]
    assert _findCodes(f'{code}{char}DOC103') == [
        (0, code),
        (len(code) + 1, 'DOC103'),
    ]


def testDocCodePattern_everyNonAsciiCharNextToCode() -> None:
    """
    Test putting every non-ASCII character up to U+FFFF, which covers most
    languages in use today, directly before or after DOC101.

    DOC101 is still found, as in "éDOC101" and "DOC101é". The only exception is
    a digit of another script directly after it, such as the fullwidth digit
    one (U+FF11). It counts as a fourth digit, like the last one of DOC1010.
    """
    for codePoint in range(0x80, 0x10000):
        char = chr(codePoint)
        assert _findCodes(char + 'DOC101') == [(1, 'DOC101')]
        if char.isdecimal():
            assert _findCodes('DOC101' + char) == []
        else:
            assert _findCodes('DOC101' + char) == [(0, 'DOC101')]


@pytest.mark.parametrize('char', NON_ASCII_LETTERS)
def testDocCodePattern_nonAsciiCharNextToInvalidCode(char: str) -> None:
    """
    Test putting a non-ASCII letter directly around an invalid code.

    The code stays invalid, so there is no match. For example, "éDOC1010é" and
    "éXDOC101é" contain no pydoclint code.
    """
    assert _findCodes(f'{char}DOC1010{char}') == []
    assert _findCodes(f'{char}XDOC101{char}') == []


@pytest.mark.parametrize(
    ('comment', 'expected'),
    [
        (
            '# explanation noqa: doc101, DOC202, f401 trailing',
            {'DOC101', 'DOC202'},
        ),
        (
            '# NOQA: DOC105',
            {'DOC105'},
        ),
        (
            '# noqa: DOC1',
            {'DOC1'},
        ),
        (
            '# noqa: DOC10',
            {'DOC10'},
        ),
        (
            '# comment before NOQA : DOC301 extra DOC302',
            {'DOC301', 'DOC302'},
        ),
        (
            '# comment before NOQA : DOC301 extra DOC302, and DOC5',
            {'DOC301', 'DOC302', 'DOC5'},
        ),
        (
            '# noqa: XDOC101, DOC1030, DOC2',
            {'DOC2'},
        ),
        (
            '# DOC101 comes before noqa: DOC103',
            {'DOC103'},
        ),
        (
            '# noqa: F401, W503',
            set(),
        ),
        (
            '# noqa DOC101',
            set(),
        ),
        (
            '# nothing interesting here',
            set(),
        ),
    ],
)
def testParseNoqaComment(comment: str, expected: set[str]) -> None:
    """
    Ensure DOC codes are only read after ``noqa`` and a colon, and that codes
    of other linters are ignored.

    For example, "# noqa: F401, DOC101" has the code DOC101, but "# noqa
    DOC101" and "# DOC101" have none.
    """
    assert parseNoqaComment(comment) == expected


@pytest.mark.parametrize(
    ('codeText', 'expected'),
    [
        # Too many digits: not a pydoclint code, so nothing may match
        ('DOC1010', set()),
        ('DOC10101', set()),
        ('DOC' + '1' * 50, set()),
        ('doc1010', set()),
        ('DOC1010xx', set()),
        ('DOC1010, DOC1030', set()),
        # Too few digits, or digits that don't follow "DOC" directly
        ('DOC', set()),
        ('DOCxxx', set()),
        ('DOC 101', set()),
        ('DOC-101', set()),
        ('DOC_101', set()),
        # The tail of another linter's code
        ('XDOC101', set()),
        ('xdoc101', set()),
        ('PYDOC1', set()),
        ('1DOC101', set()),
        # An invalid code must not hide the valid code next to it
        ('DOC1010, DOC103', {'DOC103'}),
        ('DOC103, DOC1010', {'DOC103'}),
        ('XDOC101, DOC103', {'DOC103'}),
        ('DOC103, XDOC101', {'DOC103'}),
        ('DOC1010, DOC101', {'DOC101'}),
        ('XDOC101, DOC101', {'DOC101'}),
        # Codes without a separator: only the first one counts
        ('DOC101DOC103', {'DOC101'}),
        ('DOC1xxDOC2xx', {'DOC1'}),
        ('F401DOC101', set()),
        # Placeholder letters stand for a whole category
        ('DOC1xx', {'DOC1'}),
        ('DOC1XX', {'DOC1'}),
        ('doc1xx', {'DOC1'}),
        ('DOC10x', {'DOC10'}),
        ('DOC1xx, DOC2xx', {'DOC1', 'DOC2'}),
        ('DOC1xx, DOC203', {'DOC1', 'DOC203'}),
        # Non-ASCII text next to a code, without a space in between
        ('DOC101这里不需要', {'DOC101'}),
        ('忽略DOC101', {'DOC101'}),
        ('忽略DOC101这里不需要', {'DOC101'}),
        ('DOC101和DOC103', {'DOC101', 'DOC103'}),
        ('DOC101は不要', {'DOC101'}),
        ('DOC101은 제외', {'DOC101'}),
        ('DOC101и DOC103', {'DOC101', 'DOC103'}),
        ('DOC1这一类', {'DOC1'}),
        ('DOC1010这里不需要', set()),
        ('忽略XDOC101', set()),
        # Separators and punctuation
        ('DOC101,DOC103', {'DOC101', 'DOC103'}),
        ('DOC101 DOC103', {'DOC101', 'DOC103'}),
        ('DOC101\tDOC103', {'DOC101', 'DOC103'}),
        ('DOC101;DOC103', {'DOC101', 'DOC103'}),
        ('DOC101/DOC103', {'DOC101', 'DOC103'}),
        ('DOC101\u3001DOC103', {'DOC101', 'DOC103'}),  # ideographic comma
        ('DOC101\uff0cDOC103', {'DOC101', 'DOC103'}),  # fullwidth comma
        ('DOC101\u00a0DOC103', {'DOC101', 'DOC103'}),  # no-break space
        ('(DOC101)', {'DOC101'}),
        ('[DOC101]', {'DOC101'}),
        ('`DOC101`', {'DOC101'}),
        ('DOC101.', {'DOC101'}),
        ('DOC101: the reason', {'DOC101'}),
        ('DOC101 # another comment', {'DOC101'}),
        # Repeated and overlapping codes
        ('DOC101, DOC101', {'DOC101'}),
        ('DOC101, doc101', {'DOC101'}),
        ('DOC1, DOC10, DOC101', {'DOC1', 'DOC10', 'DOC101'}),
        # No code after the colon
        ('', set()),
        (' ', set()),
        (',', set()),
    ],
)
@pytest.mark.parametrize('noqa', ['# noqa: ', '# noqa:', '# reason NOQA : '])
def testParseNoqaComment_codeBoundaries(
        noqa: str, codeText: str, expected: set[str]
) -> None:
    """
    Ensure the parser tells codes apart from the text around them, however the
    comment is written before the codes.
    """
    assert parseNoqaComment(noqa + codeText) == expected


@pytest.mark.parametrize('code', ALL_CODES)
@pytest.mark.parametrize(
    ('template', 'suppressesCode'),
    [
        ('{code}', True),
        ('{code}这里不需要', True),
        ('{code}x', True),
        ('{code}0', False),
        ('X{code}', False),
    ],
)
def testNoqaCommentSuppressesOnlyItsOwnCode(
        template: str, suppressesCode: bool, code: str
) -> None:
    """
    Ensure a complete code suppresses itself and no other code, and that a
    longer code around it suppresses nothing, for every violation code.
    """
    suppressedCodes = parseNoqaComment('# noqa: ' + template.format(code=code))
    actual = {c for c in ALL_CODES if codeIsSuppressed(c, suppressedCodes)}
    assert actual == ({code} if suppressesCode else set())


@pytest.mark.parametrize('category', ['0', '1', '2', '3', '4', '5', '6'])
@pytest.mark.parametrize('suffix', ['', 'xx', 'XX'])
def testNoqaCommentSuppressesWholeCategory(suffix: str, category: str) -> None:
    """
    Ensure ``DOC1``, ``DOC1xx``, and so on suppress all the codes of their
    category and none of another category.
    """
    suppressedCodes = parseNoqaComment(f'# noqa: DOC{category}{suffix}')
    actual = {c for c in ALL_CODES if codeIsSuppressed(c, suppressedCodes)}
    expected = {c for c in ALL_CODES if c[len('DOC')] == category}
    assert expected  # guards against a category without any codes
    assert actual == expected


@pytest.mark.parametrize(
    ('src', 'expected'),
    [
        (
            dedent(
                """
                def funcOne():
                    pass  # noqa: DOC101
                def funcTwo():
                    pass  # comment noqa: doc202 extra
                """
            ).strip(),
            {
                2: {'DOC101'},
                4: {'DOC202'},
            },
        ),
        (
            dedent(
                """
                def funcOne():  # NOQA: DOC101, DOC102
                    pass
                def funcTwo():
                    pass  # random text NOQA: DOC201 doc202 trailing
                """
            ).strip(),
            {
                1: {'DOC101', 'DOC102'},
                4: {'DOC201', 'DOC202'},
            },
        ),
    ],
)
def testCollectNoqaCodesByLine(
        src: str, expected: dict[int, set[str]]
) -> None:
    assert collectNoqaCodesByLine(src) == expected


@pytest.mark.parametrize(
    ('suppressedCodes', 'code', 'expected'),
    [
        (set(), 'DOC101', False),
        ({'DOC101'}, 'DOC101', True),
        ({'DOC1'}, 'DOC101', True),
        ({'DOC10'}, 'DOC107', True),
        ({'DOC10'}, 'DOC107535789513587abcde', True),
        ({'DOC102'}, 'DOC101', False),
        ({'DOC2'}, 'DOC101', False),
    ],
)
def testCodeIsSuppressed(
        suppressedCodes: set[str], code: str, expected: bool
) -> None:
    assert codeIsSuppressed(code, suppressedCodes) is expected
