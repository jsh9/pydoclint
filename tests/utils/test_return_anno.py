import pytest

from pydoclint.utils.return_anno import ReturnAnnotation


@pytest.mark.parametrize(
    ('annotation', 'expected'),
    [
        (None, False),
        ('', False),
        ('    ', False),
        ('Tuple[int]', True),
        ('Tuple[int, str]', True),
        ('Tuple[int, str, bool]', True),
        ('Tuple[int, str, None, Dict[str, Any]]', True),
        ('Tuple[int, ...]', True),
        ('tuple[int, str]', True),
        ('Optional[Tuple[int, str]]', False),
        ('Union[Tuple[int, str], Tuple[int, str]]', False),
        ('tuple[int, str] | tuple[int, bool]', False),
        ('tuple[str, str, bool, bool] | None', False),
        ('tuple[int | str, str | bool, bool | float]', True),
        ('int', False),
        ('(int, str, bool)', False),
        ('tuple(int, str, bool)', False),
        ('Tuple(int, str, bool)', False),
        ('tuple(1, 2, 3)', False),
        ("'tuple[int, int, str]'", True),
        ('"tuple[int, int, str]"', True),
        ("'tuple'[int, int, str]", True),
        ('Annotated[int, "#x"]', False),
        ("Literal['a]', 'b']", False),
        ('tuple[Annotated[int, "#x"], str]', True),
        ("Tuple[Literal['a]', 'b'], int]", True),
        ('tuple[]', False),
        ('int |', False),
        ('tuple[()]', True),
        ('Tuple[...]', True),
        ('tuple[list[int]]', True),
        ('tuple[Annotated[int, "#x"]]', True),
        ('tuple[Annotated[int, "#x"], ...]', True),
        # The whole annotation or only the head can be a forward reference
        ("'Tuple'[int]", True),
        ('"Tuple"[int, str]', True),
        ("' tuple[int, str] '", True),
        ('  tuple[int, str]  ', True),
        ('"tuple[Annotated[int, \'#x\'], str]"', True),
        ("'int'", False),
        ("'list[int]'", False),
        ("'list'[int]", False),
        ("'tuple[int, str] | None'", False),
        ("'not valid ['", False),
        ("''", False),
        ("' '", False),
        # Backticks can wrap the whole annotation
        ('`tuple[int, str]`', True),
        ('``tuple[int, str]``', True),
        ('`int`', False),
        ('``', False),
        # Only top-level `tuple[...]`/`Tuple[...]` is a tuple
        ('typing.Tuple[int, str]', False),
        ('tuple', False),
        ('Tuple', False),
        ('list[tuple[int, str]]', False),
        ('tuple[int, str][0]', False),
        ('tuple[int][str, bool]', False),
        ('tuple[int, str].count', False),
        ('tuple[int, str],', False),
        ('tuple[int, str] and None', False),
        # Malformed annotations aren't tuples (and they don't raise)
        ('tuple[int', False),
        ('tuple[int, str', False),
        ('tuple[int, str]]', False),
        ('tuple[int str]', False),
        ('tuple[\x00]', False),
        ("tuple['int, str]", False),
        # Quotes already stripped (as from a generator's return type), so the
        # `#` starts a comment and the `]` ends the string too early
        ('Annotated[int, #x]', False),
        ('tuple[Annotated[int, #x], str]', False),
        ("Literal['a], b]", False),
        ("Tuple[Literal['a], b], int]", False),
    ],
)
def testIsTuple(annotation: str | None, expected: bool) -> None:
    retAnno = ReturnAnnotation(annotation=annotation)
    assert retAnno._isTuple() == expected


@pytest.mark.parametrize(
    ('annotation', 'expected'),
    [
        (None, []),
        ('int', ['int']),
        ('Tuple[int]', ['int']),
        ('Tuple[int, str]', ['int', 'str']),
        ('Tuple[int, ...]', ['Tuple[int, ...]']),
        ('tuple[()]', []),
        ('tuple[list[int]]', ['list[int]']),
        ('Tuple["MyClass", int]', ['MyClass', 'int']),
        ('Annotated[int, "#x"]', ['Annotated[int, #x]']),
        ("Literal['a]', 'b']", ["Literal['a], b]"]),
        (
            "tuple[Annotated[int, \"#x\"], Literal['a]', 'b']]",
            ['Annotated[int, #x]', "Literal['a], b]"],
        ),
        # Not a tuple: the annotation stays whole
        ('', ['']),
        ('    ', ['    ']),
        ('tuple', ['tuple']),
        ('"MyClass"', ['MyClass']),
        ('Optional[Tuple[int, str]]', ['Optional[Tuple[int, str]]']),
        ('tuple[int, str] | None', ['tuple[int, str] | None']),
        ('typing.Tuple[int, str]', ['typing.Tuple[int, str]']),
        ('list[tuple[int, str]]', ['list[tuple[int, str]]']),
        ('tuple(int, str)', ['tuple(int, str)']),
        # Tuples of unknown length stay whole
        ('Tuple[...]', ['Tuple[...]']),
        ('tuple[int, ...]', ['tuple[int, ...]']),
        ('tuple["MyClass", ...]', ['tuple[MyClass, ...]']),
        ('"tuple[int, ...]"', ['tuple[int, ...]']),
        (
            'tuple[Annotated[int, "#x"], ...]',
            ['tuple[Annotated[int, #x], ...]'],
        ),
        ("Tuple[Literal['a]', 'b'], ...]", ["Tuple[Literal['a], b], ...]"]),
        # An `...` elsewhere doesn't make the tuple's length unknown
        ('tuple[Callable[..., str]]', ['Callable[..., str]']),
        ('tuple[int, Callable[..., str]]', ['int', 'Callable[..., str]']),
        ('tuple[Callable[..., str], int]', ['Callable[..., str]', 'int']),
        ('tuple[tuple[int, ...], str]', ['tuple[int, ...]', 'str']),
        ('tuple[tuple[int, ...]]', ['tuple[int, ...]']),
        # Tuples with one element
        ('tuple[int]', ['int']),
        ('tuple[int,]', ['int']),
        ('tuple[None]', ['None']),
        ('tuple["MyClass"]', ['MyClass']),
        ('tuple[int | None]', ['int | None']),
        ('tuple[dict[str, int]]', ['dict[str, int]']),
        ('tuple[a.b.MyClass]', ['a.b.MyClass']),
        ('tuple[Annotated[int, "#x"]]', ['Annotated[int, #x]']),
        ("tuple[Literal['a]', 'b']]", ["Literal['a], b]"]),
        ("tuple[Literal['a', 'b']]", ["Literal['a', 'b']"]),
        # Tuples with several elements
        ('Tuple[()]', []),
        ('tuple[int, str, bool]', ['int', 'str', 'bool']),
        ('tuple[int, None]', ['int', 'None']),
        ('tuple[int | str, bool | None]', ['int | str', 'bool | None']),
        ('tuple[dict[str, int], list[int]]', ['dict[str, int]', 'list[int]']),
        (
            'tuple[Callable[[int, str], bool], int]',
            [
                'Callable[[int, str], bool]',
                'int',
            ],
        ),
        (
            'tuple[tuple[int, str], tuple[bool]]',
            [
                'tuple[int, str]',
                'tuple[bool]',
            ],
        ),
        ('tuple[a.b.MyClass, int]', ['a.b.MyClass', 'int']),
        ('tuple[\'MyClass\', "OtherClass"]', ['MyClass', 'OtherClass']),
        ('tuple["dict[str, int]", int]', ['dict[str, int]', 'int']),
        ("tuple[Literal['a', 'b'], int]", ["Literal['a', 'b']", 'int']),
        # The whole annotation or only the head is a forward reference
        ("'tuple[int, str]'", ['int', 'str']),
        ('"Tuple[int, str]"', ['int', 'str']),
        ("' tuple[int, str] '", ['int', 'str']),
        ('  Tuple[int, str]  ', ['int', 'str']),
        ("'tuple'[int, str]", ['int', 'str']),
        ('"Tuple"[int]', ['int']),
        ('"tuple[\'MyClass\', int]"', ['MyClass', 'int']),
        ('"tuple[()]"', []),
        (
            '"tuple[Annotated[int, \'#x\'], str]"',
            [
                'Annotated[int, #x]',
                'str',
            ],
        ),
        ("'tuple[int, str] | None'", ['tuple[int, str] | None']),
        ("'not valid ['", ['not valid [']),
        # Backticks wrap the whole annotation
        ('`tuple[int, str]`', ['int', 'str']),
        ('``tuple[int, str]``', ['int', 'str']),
        ('`int`', ['int']),
        # A `,`, `#`, `[` or `]` inside a string doesn't split an element
        (
            'tuple[Annotated[int, "a, b"], str]',
            [
                'Annotated[int, a, b]',
                'str',
            ],
        ),
        ("tuple[Literal['a,b', 'c'], int]", ["Literal['a,b', 'c']", 'int']),
        ("tuple[Literal[']'], int]", ["Literal[']]", 'int']),
        ("tuple[Literal['['], int]", ["Literal['[']", 'int']),
        ("tuple[Literal['#'], int]", ["Literal['#']", 'int']),
        ("tuple['#x', int]", ['#x', 'int']),
        ('tuple[int, Annotated[str, "#x"]]', ['int', 'Annotated[str, #x]']),
        (
            'tuple[Annotated[int, "#x"], Annotated[str, "#y"]]',
            [
                'Annotated[int, #x]',
                'Annotated[str, #y]',
            ],
        ),
        (
            'Tuple[Annotated[int, "]"], Annotated[str, "["]]',
            [
                'Annotated[int, ]]',
                'Annotated[str, []',
            ],
        ),
        (
            "tuple[Annotated[Literal['a]'], 'm'], int]",
            [
                "Annotated[Literal['a]], m]",
                'int',
            ],
        ),
        # Malformed annotations stay whole (and they don't raise)
        ('int |', ['int |']),
        ('tuple[]', ['tuple[]']),
        ('tuple[int', ['tuple[int']),
        ('tuple[int, str]]', ['tuple[int, str]]']),
        ('tuple[int str]', ['tuple[int str]']),
        ('tuple[\x00]', ['tuple[\x00]']),
        ("tuple['int, str]", ['tuple[int, str]']),
        # Quotes already stripped (as from a generator's return type), so the
        # annotation can't be parsed any more
        ('Annotated[int, #x]', ['Annotated[int, #x]']),
        ('tuple[Annotated[int, #x], str]', ['tuple[Annotated[int, #x], str]']),
        ("Tuple[Literal['a], b], int]", ["Tuple[Literal['a], b], int]"]),
        # What's inside the quotes is formatted like the rest of the annotation
        ('tuple["dict[str,int]", int]', ['dict[str, int]', 'int']),
        (
            'tuple["int|None", "Optional[ int ]"]',
            ['int | None', 'Optional[int]'],
        ),
        ('tuple[" int ", str]', ['int', 'str']),
        ('tuple["dict[str,int]"]', ['dict[str, int]']),
        ('"tuple[dict[str,int],int]"', ['dict[str, int]', 'int']),
        ('tuple[\'Literal["a"]\', int]', ["Literal['a']", 'int']),
        ('tuple[\'Dict[str,"MyClass"]\', int]', ['Dict[str, MyClass]', 'int']),
        (
            'tuple[Annotated[int, "x>0"], str]',
            ['Annotated[int, x > 0]', 'str'],
        ),
        # ...unless it isn't valid Python
        ('tuple["a b", int]', ['a b', 'int']),
        ('tuple["", int]', ['', 'int']),
        ('tuple["dict[str,", int]', ['dict[str,', 'int']),
    ],
)
def testDecompose(annotation: str | None, expected: list[str]) -> None:
    retAnno = ReturnAnnotation(annotation=annotation)
    assert retAnno.decompose() == expected


@pytest.mark.parametrize(
    ('annotation', 'expected'),
    [
        (None, 'ReturnAnnotation(annotation=null)'),
        ('int', 'ReturnAnnotation(annotation="int")'),
        (
            'Tuple["MyClass", int]',
            'ReturnAnnotation(annotation="Tuple[MyClass, int]")',
        ),
        (
            'Annotated[int, "#x"]',
            'ReturnAnnotation(annotation="Annotated[int, #x]")',
        ),
        (
            "Literal['a]', 'b']",
            'ReturnAnnotation(annotation="Literal[\'a], b]")',
        ),
    ],
)
def testStrAndRepr(annotation: str | None, expected: str) -> None:
    retAnno = ReturnAnnotation(annotation=annotation)
    assert str(retAnno) == expected
    assert repr(retAnno) == expected


@pytest.mark.parametrize(
    ('annotation', 'expected'),
    [
        (None, []),
        ('', ['']),
        ('int', ['int']),
        ('"MyClass"', ['MyClass']),
        ('`int`', ['int']),
        ('Tuple[int, str]', ['Tuple[int, str]']),
        ("'tuple[int, str]'", ['tuple[int, str]']),
        ('tuple["MyClass", int]', ['tuple[MyClass, int]']),
        ('Annotated[int, "#x"]', ['Annotated[int, #x]']),
        ("Literal['a]', 'b']", ["Literal['a], b]"]),
        ("Literal['a', 'b']", ["Literal['a', 'b']"]),
        (
            'tuple[Annotated[int, "#x"], str]',
            ['tuple[Annotated[int, #x], str]'],
        ),
    ],
)
def testPutAnnotationInList(
        annotation: str | None,
        expected: list[str],
) -> None:
    retAnno = ReturnAnnotation(annotation=annotation)
    assert retAnno.putAnnotationInList() == expected


@pytest.mark.parametrize(
    ('annotation', 'rawAnnotation', 'expectedRawAnnotation', 'expected'),
    [
        (None, None, None, []),
        ('int', None, 'int', ['int']),
        ('tuple[int, str]', None, 'tuple[int, str]', ['int', 'str']),
        (
            'tuple["MyClass", int]',
            None,
            'tuple["MyClass", int]',
            [
                'MyClass',
                'int',
            ],
        ),
        # Without `rawAnnotation`, an annotation that has already lost its
        # quotes can't be parsed, so it can't be decomposed
        (
            'tuple[Annotated[int, #x], str]',
            None,
            'tuple[Annotated[int, #x], str]',
            [
                'tuple[Annotated[int, #x], str]',
            ],
        ),
        (
            'tuple[Annotated[int, #x], str]',
            'tuple[Annotated[int, "#x"], str]',
            'tuple[Annotated[int, "#x"], str]',
            ['Annotated[int, #x]', 'str'],
        ),
        (
            "tuple[Literal['a], b], int]",
            "tuple[Literal['a]', 'b'], int]",
            "tuple[Literal['a]', 'b'], int]",
            ["Literal['a], b]", 'int'],
        ),
        # `rawAnnotation` is what gets decomposed
        (
            'tuple[int, str]',
            'tuple[int, str, bool]',
            'tuple[int, str, bool]',
            [
                'int',
                'str',
                'bool',
            ],
        ),
        ('tuple[int, str]', 'int', 'int', ['tuple[int, str]']),
    ],
)
def testRawAnnotation(
        annotation: str | None,
        rawAnnotation: str | None,
        expectedRawAnnotation: str | None,
        expected: list[str],
) -> None:
    retAnno = ReturnAnnotation(annotation, rawAnnotation=rawAnnotation)
    assert retAnno.rawAnnotation == expectedRawAnnotation
    assert retAnno.annotation == ReturnAnnotation(annotation).annotation
    assert retAnno.decompose() == expected
