import string
from textwrap import dedent

import pytest

from pydoclint.utils.noqa import (
    codeIsSuppressed,
    collectNoqaCodesByLine,
    parseNoqaComment,
)
from pydoclint.utils.violation import VIOLATION_CODES, Violation

ALL_CODES: list[str] = [
    Violation(line=0, code=code).fullErrorCode for code in VIOLATION_CODES
]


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
        # An incomplete code must not hide its valid neighbors
        ('DOC1010, DOC103', {'DOC103'}),
        ('DOC103, DOC1010', {'DOC103'}),
        ('XDOC101, DOC103', {'DOC103'}),
        ('DOC103, XDOC101', {'DOC103'}),
        ('DOC1010, DOC101', {'DOC101'}),
        ('XDOC101, DOC101', {'DOC101'}),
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
        # Nothing after the colon
        ('', set()),
        (' ', set()),
        (',', set()),
    ],
)
@pytest.mark.parametrize('noqa', ['# noqa: ', '# noqa:', '# reason NOQA : '])
def testParseNoqaComment_codeBoundaries(
        noqa: str, codeText: str, expected: set[str]
) -> None:
    assert parseNoqaComment(noqa + codeText) == expected


@pytest.mark.parametrize('char', string.ascii_letters + string.digits)
def testParseNoqaComment_asciiAlphanumericBeforeCode(char: str) -> None:
    assert parseNoqaComment(f'# noqa: {char}DOC101') == set()


@pytest.mark.parametrize('char', string.digits)
@pytest.mark.parametrize('code', ['DOC1', 'DOC10', 'DOC101'])
def testParseNoqaComment_digitAfterCode(code: str, char: str) -> None:
    # Up to three digits form a longer code; a fourth digit invalidates it
    expected = set() if code == 'DOC101' else {code + char}
    assert parseNoqaComment(f'# noqa: {code}{char}') == expected


@pytest.mark.parametrize('char', string.ascii_letters + string.punctuation)
@pytest.mark.parametrize('code', ['DOC1', 'DOC10', 'DOC101'])
def testParseNoqaComment_nonDigitAfterCode(code: str, char: str) -> None:
    assert parseNoqaComment(f'# noqa: {code}{char}') == {code}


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
    suppressedCodes = parseNoqaComment('# noqa: ' + template.format(code=code))
    actual = {c for c in ALL_CODES if codeIsSuppressed(c, suppressedCodes)}
    assert actual == ({code} if suppressesCode else set())


@pytest.mark.parametrize('category', ['0', '1', '2', '3', '4', '5', '6'])
@pytest.mark.parametrize('suffix', ['', 'xx', 'XX'])
def testNoqaCommentSuppressesWholeCategory(suffix: str, category: str) -> None:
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
