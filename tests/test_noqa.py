import string
from textwrap import dedent

import pytest

from pydoclint.utils.noqa import (
    DOC_CODE_REGEX_PATTERN,
    NOQA_CODE_LIST_REGEX_PATTERN,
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

ASCII_LETTERS_AND_DIGITS: str = string.ascii_letters + string.digits

NON_ASCII_CHARS: list[str] = [
    '\u00e9',  # Latin small letter e with acute
    '\u00b2',  # superscript two
    '\u0434',  # Cyrillic letter
    '\u05d0',  # Hebrew letter
    '\u0661',  # Arabic-Indic digit one: a decimal digit, but not an ASCII one
    '\u0e01',  # Thai letter
    '\u3001',  # ideographic comma
    '\u3042',  # Hiragana letter
    '\u4e2d',  # CJK ideograph
    '\uac00',  # Hangul syllable
    '\uff0c',  # fullwidth comma
    '\uff11',  # fullwidth digit one: a decimal digit, but not an ASCII one
]

# Every non-ASCII whitespace character
NON_ASCII_WHITESPACE: str = (
    '\u0085\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007'
    '\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000'
)

# The only non-ASCII letters that are the same as an ASCII letter for a regex
# that ignores case, such as the Turkish dotless i (U+0131)
LETTERS_EQUAL_TO_ASCII: str = '\u0130\u0131\u017f\u212a'


@pytest.mark.parametrize(
    'text', ['DOC1', 'DOC10', 'DOC101', 'DOC001', 'doc101', 'Doc101']
)
def testDocCodePattern_code(text: str) -> None:
    """
    Ensure DOC_CODE_REGEX_PATTERN accepts "DOC" with one to three digits, in
    any letter case, such as DOC1 and doc101.
    """
    assert DOC_CODE_REGEX_PATTERN.fullmatch(text)


@pytest.mark.parametrize(
    'text',
    [
        # Too many or too few digits
        'DOC1010',
        'DOC' + '1' * 50,
        'DOC',
        '',
        # Only a part of the text is a code
        'DOC1xx',
        'XDOC101',
        'DOC101DOC103',
        'DOC101,',
        'DOC101\n',
        ' DOC101',
        # Similar to a code
        'DOCxxx',
        'DOC-101',
        'DOC 101',
        'DO101',
        'D0C101',  # a zero instead of the letter "O"
        'F401',
        '101',
    ],
)
def testDocCodePattern_notACode(text: str) -> None:
    """
    Ensure DOC_CODE_REGEX_PATTERN rejects a text if it isn't a DOC code, or if
    only a part of it is one, such as F401 and "DOC101,".
    """
    assert DOC_CODE_REGEX_PATTERN.fullmatch(text) is None


@pytest.mark.parametrize('numDigits', [1, 2, 3])
def testDocCodePattern_oneToThreeDigits(numDigits: int) -> None:
    """
    Ensure "DOC" with one, two, or three digits is a code, whatever the digits.

    With three digits, for example, this tries DOC000, DOC001, ..., DOC999.
    """
    for number in range(10**numDigits):
        code = 'DOC' + str(number).zfill(numDigits)
        assert DOC_CODE_REGEX_PATTERN.fullmatch(code)


@pytest.mark.parametrize('numDigits', [4, 5])
def testDocCodePattern_fourOrFiveDigits(numDigits: int) -> None:
    """
    Ensure "DOC" with four or five digits is not a code, whatever the digits.

    For example, DOC1010 is not a pydoclint code.
    """
    for number in range(10**numDigits):
        text = 'DOC' + str(number).zfill(numDigits)
        assert DOC_CODE_REGEX_PATTERN.fullmatch(text) is None


@pytest.mark.parametrize('numDigits', [6, 7, 8, 9, 10, 20, 50, 100, 1000])
def testDocCodePattern_sixOrMoreDigits(numDigits: int) -> None:
    """
    Ensure "DOC" with six or more digits is not a code either.

    There are too many such numbers to try them all, so this only tries the
    ones that repeat a single digit, such as DOC000000 and DOC111111.
    """
    for digit in string.digits:
        text = 'DOC' + digit * numDigits
        assert DOC_CODE_REGEX_PATTERN.fullmatch(text) is None


@pytest.mark.parametrize(
    'char', [*string.printable, *NON_ASCII_CHARS, *NON_ASCII_WHITESPACE]
)
@pytest.mark.parametrize('code', ['DOC1', 'DOC10', 'DOC101'])
def testDocCodePattern_charBeforeCode(code: str, char: str) -> None:
    """
    Ensure a code with one character directly before it is not a code anymore,
    as in XDOC101, "(DOC101", and "éDOC101".
    """
    assert DOC_CODE_REGEX_PATTERN.fullmatch(char + code) is None


@pytest.mark.parametrize(
    'char',
    [
        *string.ascii_letters,
        *string.punctuation,
        *string.whitespace,
        *NON_ASCII_CHARS,
        *NON_ASCII_WHITESPACE,
    ],
)
@pytest.mark.parametrize('code', ['DOC1', 'DOC10', 'DOC101'])
def testDocCodePattern_charAfterCode(code: str, char: str) -> None:
    """
    Ensure a code with one character directly after it is not a code anymore,
    as in DOC101x, "DOC101,", and "DOC101é".

    This leaves out the ASCII digits. They make another code, as in DOC10 and
    "3", or one that is too long, as in DOC101 and "0". The tests of the number
    of digits, such as ``testDocCodePattern_fourOrFiveDigits``, cover them.
    """
    assert DOC_CODE_REGEX_PATTERN.fullmatch(code + char) is None


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        # One code, of any linter and with any number of digits
        ('DOC101', 'DOC101'),
        ('doc101', 'doc101'),
        ('F401', 'F401'),
        ('ABCDEFG1234567', 'ABCDEFG1234567'),
        # Commas and whitespace, in any number, continue the list
        ('DOC101,DOC103', 'DOC101,DOC103'),
        ('DOC101 DOC103', 'DOC101 DOC103'),
        ('DOC101 , \t,, DOC103', 'DOC101 , \t,, DOC103'),
        ('F401, DOC101, E501', 'F401, DOC101, E501'),
        ('DOC101, ', 'DOC101, '),
        # Codes without a separator are still in the list
        ('DOC101DOC103', 'DOC101DOC103'),
        # Anything else ends the list
        ('DOC1xx, DOC201', 'DOC1'),
        ('DOC101 and DOC103', 'DOC101 '),
        ('DOC101, and DOC103', 'DOC101, '),
        ('DOC101; DOC103', 'DOC101'),
        ('DOC101, 103', 'DOC101, '),
        ('DOC101, DOC, DOC103', 'DOC101, '),
        ('DOC101 # noqa: DOC103', 'DOC101 '),
        ('F401, DOC101 and DOC103', 'F401, DOC101 '),
    ],
)
def testNoqaCodeListPattern(text: str, expected: str) -> None:
    """
    Ensure NOQA_CODE_LIST_REGEX_PATTERN takes codes of any linter from the
    start of a text, and stops at the first thing that is not a code.

    For example, from "F401, DOC101 and DOC103", it takes "F401, DOC101 ".
    """
    match = NOQA_CODE_LIST_REGEX_PATTERN.match(text)
    assert match is not None
    assert match.group(0) == expected


@pytest.mark.parametrize(
    'text',
    [
        '',
        ' DOC101',
        ',DOC101',
        '(DOC101)',
        '101',
        'DOC',
        'see DOC101',
        'DOC-101',
        'éDOC101',
    ],
)
def testNoqaCodeListPattern_noCodeAtStart(text: str) -> None:
    """
    Ensure NOQA_CODE_LIST_REGEX_PATTERN takes nothing from a text that doesn't
    start with a code, such as "see DOC101" and "(DOC101)".
    """
    assert NOQA_CODE_LIST_REGEX_PATTERN.match(text) is None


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
            {'DOC301'},
        ),
        (
            '# comment before NOQA : DOC301, DOC302 DOC5, and DOC6',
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
            '# noqa: F401, DOC101',
            {'DOC101'},
        ),
        (
            '# noqa DOC101',
            set(),
        ),
        (
            '# noqa= DOC101',
            set(),
        ),
        (
            '# noqa\uff1a DOC101',  # fullwidth colon
            set(),
        ),
        (
            '# DOC101',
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

    - "# noqa: F401, DOC101" has the code DOC101.
    - "# noqa DOC101" and "# DOC101" have no codes.
    """
    assert parseNoqaComment(comment) == expected


@pytest.mark.parametrize(
    ('comment', 'expected'),
    [
        # Any or no whitespace between "#" and "noqa"
        ('#noqa: DOC101', {'DOC101'}),
        ('#   noqa: DOC101', {'DOC101'}),
        ('#\tnoqa: DOC101', {'DOC101'}),
        ('## noqa: DOC101', {'DOC101'}),
        # "noqa" must be a whole word
        ('# xnoqa: DOC101', set()),
        ('# noqas: DOC101', set()),
        ('# noqa_reason: DOC101', set()),
        ('# noqas are needed here, noqa: DOC101', {'DOC101'}),
        # If "# " comes before every "noqa", the first one is read
        ('# noqa: DOC101  # noqa: DOC103', {'DOC101'}),
        ('# noqa: E501  # noqa: DOC101', set()),
        ('# noqa  # noqa: DOC101', set()),
        # If "# " comes before only one "noqa", that one is read
        ('# see the noqa docs  # noqa: DOC101', {'DOC101'}),
        ('# reason noqa: DOC103  # NOQA: DOC101', {'DOC101'}),
        ('#noqa: E501  # noqa: DOC101', {'DOC101'}),
        ('# noqas are listed  # noqa: DOC101', {'DOC101'}),
        # This is also true if it has no DOC codes, but another one has some
        ('#noqa: DOC103  # noqa: E501', set()),
        ('# reason noqa: DOC103  # noqa', set()),
        # If "# " comes before none of them, the first one is read
        ('#noqa: DOC101  #noqa: DOC103', {'DOC101'}),
        ('#noqa: DOC101  #  noqa: DOC103', {'DOC101'}),
        ('#noqa: DOC101  #\tnoqa: DOC103', {'DOC101'}),
        ('# see the noqa docs, noqa: DOC101', set()),
    ],
)
def testParseNoqaComment_whichNoqa(comment: str, expected: set[str]) -> None:
    """
    Ensure the codes are read from the right ``noqa`` of a comment.

    - If the comment has the exact text "# noqa" (in any letter case), the
      first one is read, as in flake8, even if another "noqa" comes before it.
      So "# see the noqa docs  # noqa: DOC101" has the code DOC101, and
      "# noqa: E501  # noqa: DOC101" has none.
    - Otherwise, the first word "noqa" is read. So "#noqa: DOC101" has the code
      DOC101 too.
    """
    assert parseNoqaComment(comment) == expected


@pytest.mark.parametrize(
    ('codeText', 'expected'),
    [
        # Commas and whitespace separate codes
        ('DOC101,DOC103', {'DOC101', 'DOC103'}),
        ('DOC101 DOC103', {'DOC101', 'DOC103'}),
        ('DOC101\tDOC103', {'DOC101', 'DOC103'}),
        ('DOC101 ,\t, DOC103,', {'DOC101', 'DOC103'}),
        # An explanation after the last code
        ('DOC101, DOC103 the reason', {'DOC101', 'DOC103'}),
        ('DOC101, DOC103: the reason', {'DOC101', 'DOC103'}),
        ('DOC101, DOC103. The reason', {'DOC101', 'DOC103'}),
        ('DOC101, DOC103 (the reason)', {'DOC101', 'DOC103'}),
        ('DOC101, DOC103 # the reason', {'DOC101', 'DOC103'}),
        ('DOC101,DOC103这里不需要', {'DOC101', 'DOC103'}),
        ('DOC101 , DOC103は不要', {'DOC101', 'DOC103'}),
        ('DOC101, DOC103은 제외', {'DOC101', 'DOC103'}),
        # The list ends at the first thing that is not a code
        ('DOC101 and DOC103', {'DOC101'}),
        ('DOC101, and DOC103', {'DOC101'}),
        ('DOC101;DOC103', {'DOC101'}),
        ('DOC101/DOC103', {'DOC101'}),
        ('DOC101, 1, DOC103', {'DOC101'}),
        ('DOC101, DOC, DOC103', {'DOC101'}),
        ('DOC101和DOC103', {'DOC101'}),
        ('DOC101 和 DOC103', {'DOC101'}),
        ('DOC101и DOC103', {'DOC101'}),
        # Nothing counts if the list doesn't start right after the colon
        ('see DOC101', set()),
        ('(DOC101)', set()),
        ('`DOC101`', set()),
        (',DOC101', set()),
        ('忽略DOC101', set()),
        ('', set()),
        (' ', set()),
        (',', set()),
        # Codes of other linters are skipped, but don't end the list
        ('F401, DOC101', {'DOC101'}),
        ('F401 DOC101 E501 DOC103', {'DOC101', 'DOC103'}),
        ('F401, E501', set()),
        # So are longer codes that have a DOC code inside them
        ('DOC1010', set()),
        ('DOC' + '1' * 50, set()),
        ('DOC1010, DOC103', {'DOC103'}),
        ('DOC103, DOC1010', {'DOC103'}),
        ('XDOC101', set()),
        ('XDOC101, DOC103', {'DOC103'}),
        ('PYDOC1', set()),
        # Codes without a separator count as one code, which doesn't exist
        ('DOC101DOC103', set()),
        ('DOC101xDOC103', set()),
        ('DOC101F401', set()),
        ('DOC101DOC103, DOC201', {'DOC201'}),
        # Letters without digits end the list, also right after a code
        ('DOC1xx', {'DOC1'}),
        ('DOC1XX', {'DOC1'}),
        ('DOC10x', {'DOC10'}),
        ('DOC201, DOC1xx', {'DOC201', 'DOC1'}),
        ('DOC1xx, DOC201', {'DOC1'}),
        # Not codes
        ('DOC', set()),
        ('DOCxxx', set()),
        ('DOC 101', set()),
        ('DOC-101', set()),
        ('DOC_101', set()),
        # Case, repeated and overlapping codes
        ('doc101, Doc103', {'DOC101', 'DOC103'}),
        ('DOC101, DOC101, doc101', {'DOC101'}),
        ('DOC1, DOC10, DOC101', {'DOC1', 'DOC10', 'DOC101'}),
    ],
)
@pytest.mark.parametrize(
    'noqa',
    ['# noqa: ', '# noqa:', '# noqa:  \t', '# noqa\t: ', '# reason NOQA : '],
)
def testParseNoqaComment_codeList(
        noqa: str, codeText: str, expected: set[str]
) -> None:
    """
    Ensure only the DOC codes in the list right after the colon count.

    - "# noqa: DOC101 and DOC103" only has DOC101, because "and" ends the list.
    - "# noqa: see DOC101" has no codes, because the list must start right after
      the colon.

    Every case runs with several ways to write the comment up to the colon,
    such as "# noqa:" and "# reason NOQA :".
    """
    assert parseNoqaComment(noqa + codeText) == expected


@pytest.mark.parametrize(
    ('chars', 'expected'),
    [
        (',' + string.whitespace, {'DOC101', 'DOC103'}),
        (NON_ASCII_WHITESPACE, {'DOC101', 'DOC103'}),
        (ASCII_LETTERS_AND_DIGITS, set()),
        (string.punctuation.replace(',', ''), {'DOC101'}),
        (LETTERS_EQUAL_TO_ASCII, set()),
        (NON_ASCII_CHARS, {'DOC101'}),
    ],
    ids=[
        'separators',
        'non-ASCII whitespace',
        'letters and digits',
        'punctuation',
        'letters equal to ASCII letters',
        'non-ASCII characters',
    ],
)
def testParseNoqaComment_charBetweenCodes(
        chars: str | list[str], expected: set[str]
) -> None:
    """
    Test putting one character between DOC101 and DOC103.

    - A comma or whitespace separates them, so both codes count.
    - An ASCII letter or digit joins them into one unknown code, such as
      DOC101xDOC103, so neither code counts. As in flake8, this is also true
      for the four letters in LETTERS_EQUAL_TO_ASCII.
    - Any other character ends the list, so only DOC101 counts. For example,
      this is the case for "DOC101;DOC103" and "DOC101éDOC103".
    """
    for char in chars:
        assert parseNoqaComment(f'# noqa: DOC101{char}DOC103') == expected


@pytest.mark.parametrize(
    ('chars', 'expected'),
    [
        (string.whitespace, {'DOC101'}),
        (NON_ASCII_WHITESPACE, {'DOC101'}),
        (ASCII_LETTERS_AND_DIGITS + string.punctuation, set()),
        (NON_ASCII_CHARS, set()),
    ],
    ids=[
        'whitespace',
        'non-ASCII whitespace',
        'other ASCII characters',
        'non-ASCII characters',
    ],
)
def testParseNoqaComment_charBeforeFirstCode(
        chars: str | list[str], expected: set[str]
) -> None:
    """
    Test putting one character between the colon and the first code.

    - Whitespace is allowed there, so DOC101 counts.
    - An ASCII letter becomes a part of the code: XDOC101 is not a pydoclint
      code, so nothing counts.
    - With any other character, the comment has no list of codes, so nothing
      counts. For example, this is the case for "# noqa:(DOC101".
    """
    for char in chars:
        assert parseNoqaComment(f'# noqa:{char}DOC101') == expected


@pytest.mark.parametrize(
    ('chars', 'expected'),
    [
        (string.digits, set()),
        (string.ascii_letters, {'DOC101'}),
        (string.punctuation + string.whitespace, {'DOC101'}),
        (NON_ASCII_WHITESPACE, {'DOC101'}),
        (NON_ASCII_CHARS, {'DOC101'}),
    ],
    ids=[
        'digits',
        'letters',
        'punctuation and whitespace',
        'non-ASCII whitespace',
        'non-ASCII characters',
    ],
)
def testParseNoqaComment_charAfterLastCode(
        chars: str | list[str], expected: set[str]
) -> None:
    """
    Test putting one character directly after the last code.

    - An ASCII digit changes the code: DOC1010 is not a pydoclint code, so
      nothing counts.
    - Any other character only ends the list, so DOC101 still counts. For
      example, this is the case for "DOC101.", "DOC101x", and "DOC101é".
    """
    for char in chars:
        assert parseNoqaComment(f'# noqa: DOC101{char}') == expected


def testParseNoqaComment_everyOtherCharBetweenCodes() -> None:
    """
    Ensure every non-ASCII character up to U+FFFF, which covers most languages
    in use today, ends the list. So with such a character between DOC101 and
    DOC103, only DOC101 counts, as in "DOC101éDOC103".

    This leaves out NON_ASCII_WHITESPACE and LETTERS_EQUAL_TO_ASCII, which
    ``testParseNoqaComment_charBetweenCodes`` covers.
    """
    for codePoint in range(0x80, 0x10000):
        char = chr(codePoint)
        if char not in NON_ASCII_WHITESPACE + LETTERS_EQUAL_TO_ASCII:
            comment = f'# noqa: DOC101{char}DOC103'
            assert parseNoqaComment(comment) == {'DOC101'}


@pytest.mark.parametrize('code', ALL_CODES)
@pytest.mark.parametrize(
    'template',
    [
        '{code}',
        '{code}x',
        '{code}这里不需要',
        '{code} the reason',
        'F401, {code}',
    ],
)
def testNoqaCommentSuppressesOnlyItsOwnCode(template: str, code: str) -> None:
    """
    Ensure a comment with one DOC code in its list suppresses that code and no
    other, for every violation code.

    For example, these comments suppress DOC101, but not DOC102 or DOC201:

    - "# noqa: DOC101"
    - "# noqa: F401, DOC101"
    - "# noqa: DOC101 the reason"
    """
    suppressedCodes = parseNoqaComment('# noqa: ' + template.format(code=code))
    assert [c for c in ALL_CODES if codeIsSuppressed(c, suppressedCodes)] == [
        code
    ]


@pytest.mark.parametrize('code', ALL_CODES)
@pytest.mark.parametrize(
    'template', ['{code}0', 'X{code}', '{code}F401', 'see {code}']
)
def testNoqaCommentWithoutTheCodeSuppressesNothing(
        template: str, code: str
) -> None:
    """
    Ensure a code suppresses nothing if it is only a part of a longer code, or
    if it is not in the list, for every violation code.

    - In DOC1010, XDOC101, and DOC101F401, DOC101 is a part of a longer code.
    - In "# noqa: see DOC101", DOC101 is not in the list, because "see" comes
      right after the colon.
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
