import string
from textwrap import dedent

import pytest

from pydoclint.utils.noqa import (
    DOC_CODE_REGEX_PATTERN,
    codeIsSuppressed,
    collectNoqaCodesByLine,
    parseNoqaComment,
)

# All the violation codes in version 0.13.0. There is no need to add new ones,
# because noqa comments treat all codes in the same way.
ALL_CODES: list[str] = [
    'DOC001', 'DOC002', 'DOC003',
    'DOC101', 'DOC102', 'DOC103', 'DOC104', 'DOC105', 'DOC106',
    'DOC107', 'DOC108', 'DOC109', 'DOC110', 'DOC111',
    'DOC201', 'DOC202', 'DOC203',
    'DOC301', 'DOC302', 'DOC303', 'DOC304', 'DOC305', 'DOC306', 'DOC307',
    'DOC401', 'DOC402', 'DOC403', 'DOC404', 'DOC405',
    'DOC501', 'DOC502', 'DOC503', 'DOC504',
    'DOC601', 'DOC602', 'DOC603', 'DOC604', 'DOC605', 'DOC606', 'DOC607',
]  # fmt: skip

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


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        # One to three digits
        ('DOC1', ['DOC1']),
        ('DOC10', ['DOC10']),
        ('DOC101', ['DOC101']),
        ('DOC001', ['DOC001']),
        # Any case, and the match keeps the case of the text
        ('doc101', ['doc101']),
        ('Doc101', ['Doc101']),
        ('dOC101', ['dOC101']),
        # Anywhere in the text
        (' DOC101', ['DOC101']),
        ('DOC101 ', ['DOC101']),
        ('see DOC101 here', ['DOC101']),
        ('first line\nDOC101\nlast line', ['DOC101']),
        # Every match, in the order of the text, including repeated ones
        ('DOC103, DOC101', ['DOC103', 'DOC101']),
        ('DOC101,DOC101', ['DOC101', 'DOC101']),
        ('DOC1 doc10 DOC101', ['DOC1', 'doc10', 'DOC101']),
        # Letters after the digits are not part of the match
        ('DOC1xx', ['DOC1']),
        ('DOC10x', ['DOC10']),
        ('DOC101abc', ['DOC101']),
        # Punctuation next to the code is not part of the match
        ('_DOC101_', ['DOC101']),
        ('(DOC101)', ['DOC101']),
        ('DOC101.5', ['DOC101']),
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
        ('F401DOC101', []),
        # Codes without a separator: only the first one counts, because the
        # next one comes right after a digit or letter
        ('DOC101DOC103', ['DOC101']),
        ('DOC1xxDOC2xx', ['DOC1']),
        # A digit of another script counts as a digit too
        ('DOC101\uff11', []),  # fullwidth digit one
        ('DOC101\u0663', []),  # Arabic-Indic digit three
        ('DOC101\U0001d7d9', []),  # mathematical double-struck digit one
        ('DOC1\uff11', ['DOC1\uff11']),
        # Other characters for numbers are not digits
        ('DOC101\u00b2', ['DOC101']),  # superscript two
        ('DOC101\u00bd', ['DOC101']),  # one half
        # Emojis
        ('DOC101\U0001f642', ['DOC101']),
        ('\U0001f642DOC101', ['DOC101']),
        # A rejected candidate must not hide the next code
        ('DOC1010 DOC103', ['DOC103']),
        ('XDOC101 DOC103', ['DOC103']),
        ('DOC DOC103', ['DOC103']),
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
def testDocCodePattern(text: str, expected: list[str]) -> None:
    """
    Ensure DOC_CODE_REGEX_PATTERN finds every code in a text, and nothing that
    only looks like a code.

    For example, it finds DOC101 and DOC103 in "DOC101, DOC103", but nothing in
    "DOC1010".
    """
    assert DOC_CODE_REGEX_PATTERN.findall(text) == expected


@pytest.mark.parametrize('numDigits', [1, 2, 3])
def testDocCodePattern_oneToThreeDigits(numDigits: int) -> None:
    """
    Ensure "DOC" with one, two, or three digits is a code, whatever the digits.

    With three digits, for example, this tries DOC000, DOC001, ..., DOC999.
    """
    for number in range(10**numDigits):
        code = 'DOC' + str(number).zfill(numDigits)
        assert DOC_CODE_REGEX_PATTERN.findall(code) == [code]


@pytest.mark.parametrize('numDigits', [4, 5])
def testDocCodePattern_fourOrFiveDigits(numDigits: int) -> None:
    """
    Ensure "DOC" with four or five digits is not a code, whatever the digits.

    Finding only a part of it, such as DOC101 in DOC1010, would be wrong too.
    """
    for number in range(10**numDigits):
        text = 'DOC' + str(number).zfill(numDigits)
        assert DOC_CODE_REGEX_PATTERN.findall(text) == []


@pytest.mark.parametrize('numDigits', [6, 7, 8, 9, 10, 20, 50, 100, 1000])
def testDocCodePattern_sixOrMoreDigits(numDigits: int) -> None:
    """
    Ensure "DOC" with six or more digits is not a code either.

    There are too many such numbers to try them all, so this only tries the
    ones that repeat a single digit, such as DOC000000 and DOC111111.
    """
    for digit in string.digits:
        text = 'DOC' + digit * numDigits
        assert DOC_CODE_REGEX_PATTERN.findall(text) == []


@pytest.mark.parametrize(
    ('chars', 'code', 'expected'),
    [
        (string.ascii_letters + string.digits, 'DOC1', []),
        (string.ascii_letters + string.digits, 'DOC10', []),
        (string.ascii_letters + string.digits, 'DOC101', []),
        (string.punctuation + string.whitespace, 'DOC1', ['DOC1']),
        (string.punctuation + string.whitespace, 'DOC10', ['DOC10']),
        (string.punctuation + string.whitespace, 'DOC101', ['DOC101']),
    ],
)
def testDocCodePattern_asciiCharBeforeCode(
        chars: str, code: str, expected: list[str]
) -> None:
    """
    Test putting each printable ASCII character directly before a code.

    - A letter or digit makes it something else, so there is no match. For
      example, XDOC101 and 1DOC101 are not pydoclint codes.
    - Any other character doesn't matter, so the code is still found. For
      example, "(DOC101" and ",DOC101" both contain DOC101.
    """
    for char in chars:
        assert DOC_CODE_REGEX_PATTERN.findall(char + code) == expected


@pytest.mark.parametrize(
    ('chars', 'code', 'expected'),
    [
        ('0', 'DOC1', ['DOC10']),
        ('1', 'DOC10', ['DOC101']),
        (string.digits, 'DOC101', []),
        (
            string.ascii_letters + string.punctuation + string.whitespace,
            'DOC1',
            ['DOC1'],
        ),
        (
            string.ascii_letters + string.punctuation + string.whitespace,
            'DOC10',
            ['DOC10'],
        ),
        (
            string.ascii_letters + string.punctuation + string.whitespace,
            'DOC101',
            ['DOC101'],
        ),
    ],
)
def testDocCodePattern_asciiCharAfterCode(
        chars: str, code: str, expected: list[str]
) -> None:
    """
    Test putting each printable ASCII character directly after a code.

    - After a code with one or two digits, another digit makes a longer code.
      For example, DOC10 and "1" give DOC101. This only tries a few digits,
      because ``testDocCodePattern_oneToThreeDigits`` tries them all.
    - After a code with three digits, another digit makes it something else, so
      there is no match. For example, DOC101 and "0" give DOC1010.
    - Any other character doesn't matter, so the code is still found. For
      example, "DOC101x" and "DOC101," both contain DOC101.
    """
    for char in chars:
        assert DOC_CODE_REGEX_PATTERN.findall(code + char) == expected


@pytest.mark.parametrize('char', NON_ASCII_LETTERS)
def testDocCodePattern_nonAsciiCharNextToCode(char: str) -> None:
    """
    Test putting a non-ASCII letter directly before a code, directly after it,
    on both sides of it, or between codes.

    The letter doesn't matter, so every code is still found. For example, with
    "é" as the letter, "éDOC101", "DOC101é", and "éDOC101é" all contain DOC101,
    and "DOC1éDOC10éDOC101" contains all three codes.
    """
    # TODO: Remove this test once native mode follows flake8's rule, and change
    #  the other tests that have non-ASCII text next to a code. Then only
    #  "DOC101é" still works as described here: "éDOC101" and "éDOC101é" have
    #  no code, and "DOC1éDOC10éDOC101" only has DOC1.
    #  https://github.com/jsh9/pydoclint/pull/360
    findCodes = DOC_CODE_REGEX_PATTERN.findall
    assert findCodes(f'{char}DOC101') == ['DOC101']
    assert findCodes(f'DOC101{char}') == ['DOC101']
    assert findCodes(f'{char}DOC101{char}') == ['DOC101']
    assert findCodes(f'DOC1{char}DOC10{char}DOC101') == [
        'DOC1',
        'DOC10',
        'DOC101',
    ]


def testDocCodePattern_everyNonAsciiCharBeforeCode() -> None:
    """
    Ensure DOC101 is found right after every non-ASCII character up to U+FFFF,
    which covers most languages in use today. For example, "éDOC101" contains
    DOC101.

    This includes non-ASCII digits, such as the fullwidth digit one (U+FF11),
    although an ASCII digit before DOC101 makes it something else, as in
    1DOC101.
    """
    for codePoint in range(0x80, 0x10000):
        text = chr(codePoint) + 'DOC101'
        assert DOC_CODE_REGEX_PATTERN.findall(text) == ['DOC101']


def testDocCodePattern_everyNonAsciiCharAfterCode() -> None:
    """
    Ensure DOC101 is found right before every non-ASCII character up to U+FFFF
    that is not a decimal digit. For example, "DOC101é" contains DOC101. So
    does "DOC101²", because a superscript is not a decimal digit.
    """
    for codePoint in range(0x80, 0x10000):
        if not chr(codePoint).isdecimal():
            text = 'DOC101' + chr(codePoint)
            assert DOC_CODE_REGEX_PATTERN.findall(text) == ['DOC101']


def testDocCodePattern_everyNonAsciiDigitAfterCode() -> None:
    """
    Ensure DOC101 is not found right before a non-ASCII decimal digit, for
    every such digit up to U+FFFF.

    For example, the fullwidth digit one (U+FF11) counts as a fourth digit,
    like the last one of DOC1010.
    """
    for codePoint in range(0x80, 0x10000):
        if chr(codePoint).isdecimal():
            text = 'DOC101' + chr(codePoint)
            assert DOC_CODE_REGEX_PATTERN.findall(text) == []


@pytest.mark.parametrize('char', NON_ASCII_LETTERS)
def testDocCodePattern_nonAsciiCharNextToInvalidCode(char: str) -> None:
    """
    Test putting a non-ASCII letter directly around an invalid code.

    The code stays invalid, so there is no match. For example, "éDOC1010é" and
    "éXDOC101é" contain no pydoclint code.
    """
    assert DOC_CODE_REGEX_PATTERN.findall(f'{char}DOC1010{char}') == []
    assert DOC_CODE_REGEX_PATTERN.findall(f'{char}XDOC101{char}') == []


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
        ('F401DOC101', set()),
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
    Ensure the parser returns exactly the valid codes after the colon, whatever
    text is next to them.

    - "# noqa: DOC1010, DOC103" only has DOC103.
    - "# noqa: DOC1xx" has DOC1.

    Every case runs with and without a space after the colon, and with other
    text before ``noqa``.
    """
    assert parseNoqaComment(noqa + codeText) == expected


@pytest.mark.parametrize('code', ALL_CODES)
@pytest.mark.parametrize('textAfterCode', ['', 'x', '这里不需要'])
def testNoqaCommentSuppressesOnlyItsOwnCode(
        textAfterCode: str, code: str
) -> None:
    """
    Ensure a comment with one complete code suppresses that code and no other,
    for every violation code.

    For example, "# noqa: DOC101" and "# noqa: DOC101x" suppress DOC101, but
    not DOC102 or DOC201.
    """
    suppressedCodes = parseNoqaComment(f'# noqa: {code}{textAfterCode}')
    assert [c for c in ALL_CODES if codeIsSuppressed(c, suppressedCodes)] == [
        code
    ]


@pytest.mark.parametrize('code', ALL_CODES)
@pytest.mark.parametrize('template', ['{code}0', 'X{code}'])
def testNoqaCommentWithLongerCodeSuppressesNothing(
        template: str, code: str
) -> None:
    """
    Ensure a longer code with a violation code inside it suppresses nothing,
    for every violation code.

    For example, DOC1010 and XDOC101 don't suppress DOC101 or any other code.
    """
    suppressedCodes = parseNoqaComment('# noqa: ' + template.format(code=code))
    assert [c for c in ALL_CODES if codeIsSuppressed(c, suppressedCodes)] == []


@pytest.mark.parametrize(
    ('category', 'expected'),
    [
        ('DOC0', ['DOC001', 'DOC002', 'DOC003']),
        (
            'DOC1',
            [
                'DOC101',
                'DOC102',
                'DOC103',
                'DOC104',
                'DOC105',
                'DOC106',
                'DOC107',
                'DOC108',
                'DOC109',
                'DOC110',
                'DOC111',
            ],
        ),
        ('DOC2', ['DOC201', 'DOC202', 'DOC203']),
        (
            'DOC3',
            [
                'DOC301',
                'DOC302',
                'DOC303',
                'DOC304',
                'DOC305',
                'DOC306',
                'DOC307',
            ],
        ),
        ('DOC4', ['DOC401', 'DOC402', 'DOC403', 'DOC404', 'DOC405']),
        ('DOC5', ['DOC501', 'DOC502', 'DOC503', 'DOC504']),
        (
            'DOC6',
            [
                'DOC601',
                'DOC602',
                'DOC603',
                'DOC604',
                'DOC605',
                'DOC606',
                'DOC607',
            ],
        ),
        # Two digits only cover a part of a category
        ('DOC11', ['DOC110', 'DOC111']),
        # There are no such codes
        ('DOC7', []),
    ],
)
@pytest.mark.parametrize('suffix', ['', 'x', 'xx', 'XX'])
def testNoqaCommentSuppressesWholeCategory(
        suffix: str, category: str, expected: list[str]
) -> None:
    """
    Ensure the first digits of a code suppress all the codes that start with
    them and no other code, with or without letters in place of the other
    digits.

    For example, "# noqa: DOC2" and "# noqa: DOC2xx" both suppress DOC201,
    DOC202, and DOC203.
    """
    suppressedCodes = parseNoqaComment(f'# noqa: {category}{suffix}')
    assert [
        c for c in ALL_CODES if codeIsSuppressed(c, suppressedCodes)
    ] == expected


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
