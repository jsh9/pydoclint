import ast

import pytest

from pydoclint.utils.generic import (
    NameKind,
    classifyName,
    collectFuncArgs,
    isPrivateName,
    isUnderscoreOnlyName,
    specialEqual,
    stripQuotes,
)

src1 = """
def func1(
        arg1: int, *,
        arg2: str, arg3: bool,
        **kwargs) -> float:
    return 2.0
"""

expected1 = ['arg1', 'arg2', 'arg3', '**kwargs']

src2 = """
def func2(*, arg1,
        arg2, arg3,
            **kwargs):
    pass
"""

expected2 = ['arg1', 'arg2', 'arg3', '**kwargs']

src3 = """
def func3(arg1,
          arg2, *args,
          **kwargs):
    print(2)
"""

expected3 = ['arg1', 'arg2', '*args', '**kwargs']

src4 = """
def func4(*args):
    print(2)
"""

expected4 = ['*args']

src5 = """
def func5(**kwargs):
    print(2)
"""

expected5 = ['**kwargs']

src6 = """
def func6(*, arg1, arg2):
    print(2)
"""

expected6 = ['arg1', 'arg2']


@pytest.mark.parametrize(
    ('src', 'expected'),
    [
        (src1, expected1),
        (src2, expected2),
        (src3, expected3),
        (src4, expected4),
        (src5, expected5),
        (src6, expected6),
    ],
)
def testCollectFuncArgs(src: str, expected: list[str]) -> None:
    tree = ast.parse(src)
    out = collectFuncArgs(tree.body[0])
    assert [_.arg for _ in out] == expected


@pytest.mark.parametrize(
    ('string', 'expected'),
    [
        ('"Hello" \'world\'!', 'Hello world!'),
        (
            '"Hello" and "Goodbye", but Literal["This"] remains untouched',
            'Hello and Goodbye, but Literal["This"] remains untouched',
        ),
        ('Literal["abc", \'def\']', 'Literal["abc", \'def\']'),
        (
            'Union["MyClass", Literal["abc", "def"]]',
            'Union[MyClass, Literal["abc", "def"]]',
        ),
        # A `]` inside quotes doesn't end the `Literal`
        ("Literal['a]b', 'c']  # x", "Literal['a]b', 'c']  # x"),
        ('List[Literal["a]", "b"], "C"]', 'List[Literal["a]", "b"], C]'),
        ("Literal['it\\'s]', 'c']", "Literal['it\\'s]', 'c']"),
        # With unbalanced quotes, the `Literal` ends at the first `]`
        ("Literal['a], 'B'", "Literal['a], B"),
        ('Optional["MyClass"]', 'Optional[MyClass]'),
        ('Optional[MyClass]', 'Optional[MyClass]'),
        ('````', ''),
        ('``1``', '1'),
        ('``', ''),
        ('`2`', '2'),
    ],
)
def testStripQuotes(string: str, expected: str) -> None:
    assert stripQuotes(string) == expected


@pytest.mark.parametrize(
    ('str1', 'str2', 'expected'),
    [
        ('', '', True),  # truly equal
        ('"', '"', True),  # truly equal
        ("'", "'", True),  # truly equal
        ('"', "'", True),
        ('Hello" world\' 123', 'Hello" world\' 123', True),  # truly equal
        ('Hello" world\' 123', "Hello' world' 123", True),
        ('Hello" world\' 123', 'Hello\' world" 123', True),
        ('Hello" world\' 123', "Hello' world` 123", False),
        ('Hello" world\' 123', 'Hello\' world" 1234', False),
        # Inline comments are ignored, but a `#` inside quotes isn't one
        ('int  # noqa', 'int', True),
        ("str, default='#1f77b4'", "str, default='#ff0000'", False),
        ("str, default='#fff'  # noqa", 'str, default="#fff"', True),
    ],
)
def testSpecialEqual(str1: str, str2: str, expected: bool) -> None:
    assert specialEqual(str1, str2) == expected


@pytest.mark.parametrize(
    ('name', 'expectedKind'),
    [
        ('', NameKind.PUBLIC),
        ('value', NameKind.PUBLIC),
        ('value_', NameKind.PUBLIC),
        ('_value', NameKind.PRIVATE),
        ('__value', NameKind.PRIVATE),
        ('__value_', NameKind.PRIVATE),
        ('_value__', NameKind.PRIVATE),
        ('_', NameKind.UNDERSCORE_ONLY),
        ('__', NameKind.UNDERSCORE_ONLY),
        ('___', NameKind.UNDERSCORE_ONLY),
        ('__value__', NameKind.SPECIAL_DUNDER),
        ('__slots__', NameKind.SPECIAL_DUNDER),
        ('___value___', NameKind.SPECIAL_DUNDER),
    ],
)
def testClassifyName(name: str, expectedKind: NameKind) -> None:
    """Ensure each spelling maps to one consistent name category."""
    assert classifyName(name) is expectedKind
    assert isPrivateName(name) == (expectedKind is NameKind.PRIVATE)
    assert isUnderscoreOnlyName(name) == (
        expectedKind is NameKind.UNDERSCORE_ONLY
    )
