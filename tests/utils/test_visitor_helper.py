import ast
from textwrap import dedent

import pytest

from pydoclint.utils.arg import Arg, ArgList
from pydoclint.utils.return_anno import ReturnAnnotation
from pydoclint.utils.return_yield_raise import GeneratorAnnotationKind
from pydoclint.utils.unparser_custom import unparseName
from pydoclint.utils.violation import VIOLATION_CODES, Violation
from pydoclint.utils.visitor_helper import (
    _extractAnnotationSubscriptArgs,
    _extractAnnotationSubscriptSlice,
    _extractAsyncGeneratorAnnotationSubscriptArgs,
    _extractGeneratorAnnotationSubscriptArgs,
    _extractGeneratorOrAsyncGeneratorAnnotationArgs,
    _removeDocstringDefault,
    addNoteToViolations,
    addStarsToDocstringArgsWhenApplicable,
    checkNameOrderAndTypeHintsOfDocArgsAgainstCodeArgs,
    extractClassAttributesFromNode,
    extractYieldTypeFromGeneratorOrIteratorAnnotation,
    generateBareNameNote,
    getBareName,
    getDocumentedAndCodeClassArgLists,
    getReturnAnnotationToDocument,
    getReturnTypeToDocument,
    removeDocstringDefaults,
    shouldIgnoreArgumentName,
    shouldSkipCheckingPrivateFunction,
    shouldUseBareName,
    updateDocumentedArgListWithInlineDocstrings,
)


@pytest.mark.parametrize(
    ('returnAnnoText', 'generatorAnnotationKind', 'hasIter', 'expected'),
    [
        ('Generator', GeneratorAnnotationKind.GENERATOR, False, 'Generator'),
        (
            'AsyncGenerator',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            False,
            'AsyncGenerator',
        ),
        ('Generator[None]', GeneratorAnnotationKind.GENERATOR, False, 'None'),
        ('Generator[int]', GeneratorAnnotationKind.GENERATOR, False, 'int'),
        (
            'Generator[int, str]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'int',
        ),
        (
            'Generator[int, str, bool]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'int',
        ),
        (
            'AsyncGenerator[int]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            False,
            'int',
        ),
        (
            'AsyncGenerator[int, str]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            False,
            'int',
        ),
        (  # 4 Generator args are malformed; keep full annotation.
            'Generator[int, str, bool, bytes]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'Generator[int, str, bool, bytes]',
        ),
        (  # 3 AsyncGenerator args are malformed; keep full annotation.
            'AsyncGenerator[int, str, bool]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            False,
            'AsyncGenerator[int, str, bool]',
        ),
        (  # 4 AsyncGenerator args are malformed; keep full annotation.
            'AsyncGenerator[int, str, bool, bytes]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            False,
            'AsyncGenerator[int, str, bool, bytes]',
        ),
        (
            'Generator[None, None, None]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'None',
        ),
        (
            'Generator[int, None, str]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'int',
        ),
        (
            'AsyncGenerator[int, None, str]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            False,
            'AsyncGenerator[int, None, str]',
        ),
        (
            'Generator[bool, None, str]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'bool',
        ),
        (
            'Generator["MyClass", None, str]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'MyClass',
        ),
        (
            'Generator[Dict[str, int]]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'Dict[str, int]',
        ),
        (
            'Generator[Union[str, int], None, str]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'Union[str, int]',
        ),
        (
            'Generator[str | int | float | bool | "MyClass", None, str]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'str | int | float | bool | MyClass',
        ),
        (
            'Generator[Literal["a", "b", "c"], None, str]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            "Literal['a', 'b', 'c']",
        ),
        (
            'Generator[\n    Literal["a",\n"b",\n\t\n\n"c"], None, str]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            "Literal['a', 'b', 'c']",
        ),
        ('Iterator', None, True, 'Iterator'),
        ('AsyncIterator', None, True, 'AsyncIterator'),
        ('Iterable', None, True, 'Iterable'),
        ('AsyncIterable', None, True, 'AsyncIterable'),
        ('Iterator[None]', None, True, 'None'),
        ('Iterator[int]', None, True, 'int'),
        ('AsyncIterator[int]', None, True, 'int'),
        ('Iterable[int]', None, True, 'int'),
        ('AsyncIterable[int]', None, True, 'int'),
        ('Iterator[int, str]', None, True, '(int, str)'),
        ('Iterable[int, str]', None, True, '(int, str)'),
        ('AsyncIterator[int, str]', None, True, '(int, str)'),
        ('AsyncIterable[int, str]', None, True, '(int, str)'),
        ('Iterator[bool]', None, True, 'bool'),
        ('Iterator["MyClass"]', None, True, 'MyClass'),
        (
            'Iterator[Union[str, int]]',
            None,
            True,
            'Union[str, int]',
        ),
        (
            'Iterator[str | int | float | bool | "MyClass"]',
            None,
            True,
            'str | int | float | bool | MyClass',
        ),
        (
            'Iterator[Literal["a", "b", "c"]]',
            None,
            True,
            "Literal['a', 'b', 'c']",
        ),
        (
            'Iterator[\n    Literal["a",\n"b",\n\t\n\n"c"]]',
            None,
            True,
            "Literal['a', 'b', 'c']",
        ),
        # A `#` or a `]` inside a string doesn't change how the annotation
        # is parsed. See https://github.com/jsh9/pydoclint/issues/343
        ('Iterator[Annotated[int, "#x"]]', None, True, 'Annotated[int, #x]'),
        ('Iterable[Annotated[int, "#x"]]', None, True, 'Annotated[int, #x]'),
        ("Iterator[Literal['a]', 'b']]", None, True, "Literal['a], b]"),
        (
            'Generator[Annotated[int, "#x"], None, str]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'Annotated[int, #x]',
        ),
        (
            "Generator[Literal['a]', 'b'], None, str]",
            GeneratorAnnotationKind.GENERATOR,
            False,
            "Literal['a], b]",
        ),
        (
            'Generator[int, None, Annotated[int, "#x"]]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'int',
        ),
        (
            'AsyncGenerator[Annotated[int, "#x"], None]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            False,
            'Annotated[int, #x]',
        ),
        (
            "AsyncGenerator[Literal['a]', 'b']]",
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            False,
            "Literal['a], b]",
        ),
        (  # 4 Generator args are malformed; keep full annotation.
            'Generator[Annotated[int, "#x"], None, str, bytes]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'Generator[Annotated[int, #x], None, str, bytes]',
        ),
        ('Annotated[int, "#x"]', None, False, 'Annotated[int, #x]'),
        # What's inside the quotes is formatted like the rest
        ('Iterator["dict[str,int]"]', None, True, 'dict[str, int]'),
        ('Iterator["int|None"]', None, True, 'int | None'),
        (
            'Generator["dict[str,int]", None, None]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'dict[str, int]',
        ),
        # An annotation that has already lost its quotes can't be parsed;
        # keep the full annotation.
        (
            'Iterator[Annotated[int, #x]]',
            None,
            True,
            'Iterator[Annotated[int, #x]]',
        ),
        ("Iterator[Literal['a], b]]", None, True, "Iterator[Literal['a], b]]"),
        (
            'Generator[Annotated[int, #x], None, str]',
            GeneratorAnnotationKind.GENERATOR,
            False,
            'Generator[Annotated[int, #x], None, str]',
        ),
        (
            'AsyncGenerator[Annotated[int, #x], None]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            False,
            'AsyncGenerator[Annotated[int, #x], None]',
        ),
        ('Iterator[int', None, True, 'Iterator[int'),
    ],
)
def testExtractYieldTypeFromGeneratorOrIteratorAnnotation(
        returnAnnoText: str,
        generatorAnnotationKind: GeneratorAnnotationKind | None,
        hasIter: bool,
        expected: str,
) -> None:
    """
    Verify yield extraction for Generator, Iterator, and Iterable.

    The abbreviated Generator cases guard against DOC404 regressions where the
    whole annotation is compared with the docstring yield type. AsyncGenerator
    cases pass the kind flag explicitly because the production visitor owns
    annotation-kind detection.
    """
    extracted = extractYieldTypeFromGeneratorOrIteratorAnnotation(
        returnAnnoText=returnAnnoText,
        generatorAnnotationKind=generatorAnnotationKind,
        hasIteratorOrIterableAsReturnAnnotation=hasIter,
    )
    assert extracted == expected


@pytest.mark.parametrize(
    ('returnAnnoText', 'generatorAnnotationKind', 'expected'),
    [
        ('Iterator[int]', None, 'Iterator[int]'),
        (None, None, None),
        ('Annotated[int, "#x"]', None, 'Annotated[int, #x]'),
        (
            'Iterator[Annotated[int, "#x"]]',
            None,
            'Iterator[Annotated[int, #x]]',
        ),
        (
            'Generator[Annotated[int, "#x"]]',
            GeneratorAnnotationKind.GENERATOR,
            'None',
        ),
        ('Generator', GeneratorAnnotationKind.GENERATOR, 'Generator'),
        ('Generator[int]', GeneratorAnnotationKind.GENERATOR, 'None'),
        ('Generator[int, str]', GeneratorAnnotationKind.GENERATOR, 'None'),
        (
            'Generator[int, str, bool]',
            GeneratorAnnotationKind.GENERATOR,
            'bool',
        ),
        (
            'AsyncGenerator[int]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            'None',
        ),
        (
            'AsyncGenerator[int, str]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            'None',
        ),
        (  # 4 Generator args are malformed; keep full annotation.
            'Generator[int, str, bool, bytes]',
            GeneratorAnnotationKind.GENERATOR,
            'Generator[int, str, bool, bytes]',
        ),
        (  # 3 AsyncGenerator args are malformed; keep full annotation.
            'AsyncGenerator[int, str, bool]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            'AsyncGenerator[int, str, bool]',
        ),
        (  # 4 AsyncGenerator args are malformed; keep full annotation.
            'AsyncGenerator[int, str, bool, bytes]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            'AsyncGenerator[int, str, bool, bytes]',
        ),
        (
            'Generator[Dict[str, int]]',
            GeneratorAnnotationKind.GENERATOR,
            'None',
        ),
        (
            'Generator[int, None, str]',
            GeneratorAnnotationKind.GENERATOR,
            'str',
        ),
        (
            'AsyncGenerator[int, None, str]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            'AsyncGenerator[int, None, str]',
        ),
        (
            'Generator[bool, None, float]',
            GeneratorAnnotationKind.GENERATOR,
            'float',
        ),
        (
            'Generator[None, None, "MyClass"]',
            GeneratorAnnotationKind.GENERATOR,
            'MyClass',
        ),
        (
            'Generator[None, str, Union[str, int]]',
            GeneratorAnnotationKind.GENERATOR,
            'Union[str, int]',
        ),
        (
            'Generator[str, None, str | int | float | bool | "MyClass"]',
            GeneratorAnnotationKind.GENERATOR,
            'str | int | float | bool | MyClass',
        ),
        (
            'Generator[None, str, Literal["a", "b", "c"]]',
            GeneratorAnnotationKind.GENERATOR,
            "Literal['a', 'b', 'c']",
        ),
        (
            'Generator[None, str, \n    Literal["a",\n"b",\n\t\n\n"c"]]',
            GeneratorAnnotationKind.GENERATOR,
            "Literal['a', 'b', 'c']",
        ),
        # A `#` or a `]` inside a string doesn't change how the annotation
        # is parsed. See https://github.com/jsh9/pydoclint/issues/343
        (
            'Generator[int, None, Annotated[int, "#x"]]',
            GeneratorAnnotationKind.GENERATOR,
            'Annotated[int, #x]',
        ),
        (
            "Generator[int, None, Literal['a]', 'b']]",
            GeneratorAnnotationKind.GENERATOR,
            "Literal['a], b]",
        ),
        (
            'Generator[Annotated[int, "#x"], None, str]',
            GeneratorAnnotationKind.GENERATOR,
            'str',
        ),
        (
            'Generator[Annotated[int, "#x"], None]',
            GeneratorAnnotationKind.GENERATOR,
            'None',
        ),
        (
            'Generator[int, None, tuple[Annotated[int, "#x"], str]]',
            GeneratorAnnotationKind.GENERATOR,
            'tuple[Annotated[int, #x], str]',
        ),
        (
            'AsyncGenerator[Annotated[int, "#x"], None]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            'None',
        ),
        (  # 4 Generator args are malformed; keep full annotation.
            'Generator[int, None, Annotated[int, "#x"], bytes]',
            GeneratorAnnotationKind.GENERATOR,
            'Generator[int, None, Annotated[int, #x], bytes]',
        ),
        (  # 3 AsyncGenerator args are malformed; keep full annotation.
            'AsyncGenerator[int, None, Annotated[int, "#x"]]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            'AsyncGenerator[int, None, Annotated[int, #x]]',
        ),
        # What's inside the quotes is formatted like the rest
        (
            'Generator[int, None, "dict[str,int]"]',
            GeneratorAnnotationKind.GENERATOR,
            'dict[str, int]',
        ),
        (
            'Generator[int, None, tuple["int|None", str]]',
            GeneratorAnnotationKind.GENERATOR,
            'tuple[int | None, str]',
        ),
        # An annotation that has already lost its quotes can't be parsed;
        # keep the full annotation.
        (
            'Generator[int, None, Annotated[int, #x]]',
            GeneratorAnnotationKind.GENERATOR,
            'Generator[int, None, Annotated[int, #x]]',
        ),
        (
            "Generator[int, None, Literal['a], b]]",
            GeneratorAnnotationKind.GENERATOR,
            "Generator[int, None, Literal['a], b]]",
        ),
        (
            'AsyncGenerator[Annotated[int, #x], None]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            'AsyncGenerator[Annotated[int, #x], None]',
        ),
        (None, GeneratorAnnotationKind.GENERATOR, None),
        (None, GeneratorAnnotationKind.ASYNC_GENERATOR, None),
    ],
)
def testGetReturnTypeToDocument(
        returnAnnoText: str | None,
        generatorAnnotationKind: GeneratorAnnotationKind | None,
        expected: str | None,
) -> None:
    """
    Verify return-documentation type selection stays centralized, including the
    PEP 696 defaults of Generator.

    The two-argument Generator case is necessary because its second arg is
    SendType, not ReturnType, so pydoclint must compare returns against the
    default None. The generator kind is passed explicitly so that it isn't
    inferred from raw strings.
    """
    extracted = getReturnTypeToDocument(
        returnAnnotation=ReturnAnnotation(returnAnnoText),
        generatorAnnotationKind=generatorAnnotationKind,
    )
    assert extracted == expected


@pytest.mark.parametrize(
    (
        'returnAnnoText',
        'generatorAnnotationKind',
        'expectedAnnotation',
        'expectedRawAnnotation',
        'expectedDecomposed',
    ),
    [
        (None, None, None, None, []),
        ('int', None, 'int', 'int', ['int']),
        (
            'tuple["A", int]',
            None,
            'tuple[A, int]',
            'tuple["A", int]',
            ['A', 'int'],
        ),
        (
            'Iterator[tuple[int, str]]',
            None,
            'Iterator[tuple[int, str]]',
            'Iterator[tuple[int, str]]',
            ['Iterator[tuple[int, str]]'],
        ),
        (None, GeneratorAnnotationKind.GENERATOR, None, None, []),
        (
            'Generator[int]',
            GeneratorAnnotationKind.GENERATOR,
            'None',
            'None',
            ['None'],
        ),
        (
            'Generator[int, str]',
            GeneratorAnnotationKind.GENERATOR,
            'None',
            'None',
            ['None'],
        ),
        (
            'AsyncGenerator[int, str]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            'None',
            'None',
            ['None'],
        ),
        (
            'Generator[int, None, bool]',
            GeneratorAnnotationKind.GENERATOR,
            'bool',
            'bool',
            ['bool'],
        ),
        (
            'Generator[int, None, "MyClass"]',
            GeneratorAnnotationKind.GENERATOR,
            'MyClass',
            "'MyClass'",
            ['MyClass'],
        ),
        (
            'Generator[int, None, tuple[int, str]]',
            GeneratorAnnotationKind.GENERATOR,
            'tuple[int, str]',
            'tuple[int, str]',
            ['int', 'str'],
        ),
        (
            'Generator[int, None, tuple[int, ...]]',
            GeneratorAnnotationKind.GENERATOR,
            'tuple[int, ...]',
            'tuple[int, ...]',
            ['tuple[int, ...]'],
        ),
        (
            'Generator[int, None, "tuple[int, str]"]',
            GeneratorAnnotationKind.GENERATOR,
            'tuple[int, str]',
            "'tuple[int, str]'",
            ['int', 'str'],
        ),
        (
            'Generator[int, None, tuple["dict[str,int]", "MyClass"]]',
            GeneratorAnnotationKind.GENERATOR,
            'tuple[dict[str, int], MyClass]',
            "tuple['dict[str,int]', 'MyClass']",
            ['dict[str, int]', 'MyClass'],
        ),
        # A `#` or a `]` inside a string doesn't change how the annotation
        # is parsed. See https://github.com/jsh9/pydoclint/issues/343
        (
            'Generator[int, None, Annotated[int, "#x"]]',
            GeneratorAnnotationKind.GENERATOR,
            'Annotated[int, #x]',
            "Annotated[int, '#x']",
            ['Annotated[int, #x]'],
        ),
        (
            "Generator[int, None, Literal['a]', 'b']]",
            GeneratorAnnotationKind.GENERATOR,
            "Literal['a], b]",
            "Literal['a]', 'b']",
            ["Literal['a], b]"],
        ),
        (
            "Generator[int, None, tuple[Annotated[int, '#x'], Literal['a]']]]",
            GeneratorAnnotationKind.GENERATOR,
            "tuple[Annotated[int, #x], Literal['a]]]",
            "tuple[Annotated[int, '#x'], Literal['a]']]",
            ['Annotated[int, #x]', "Literal['a]]"],
        ),
        (
            'AsyncGenerator[Annotated[int, "#x"], None]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            'None',
            'None',
            ['None'],
        ),
        # Malformed annotations stay whole
        (
            'Generator[int, str, bool, bytes]',
            GeneratorAnnotationKind.GENERATOR,
            'Generator[int, str, bool, bytes]',
            'Generator[int, str, bool, bytes]',
            ['Generator[int, str, bool, bytes]'],
        ),
        (
            'Generator[int, None, Annotated[int, "#x"], bytes]',
            GeneratorAnnotationKind.GENERATOR,
            'Generator[int, None, Annotated[int, #x], bytes]',
            'Generator[int, None, Annotated[int, "#x"], bytes]',
            ['Generator[int, None, Annotated[int, #x], bytes]'],
        ),
        (
            'AsyncGenerator[int, str, bool]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            'AsyncGenerator[int, str, bool]',
            'AsyncGenerator[int, str, bool]',
            ['AsyncGenerator[int, str, bool]'],
        ),
        (
            'Generator',
            GeneratorAnnotationKind.GENERATOR,
            'Generator',
            'Generator',
            ['Generator'],
        ),
        (
            'Generator[int, None, Annotated[int, #x]]',
            GeneratorAnnotationKind.GENERATOR,
            'Generator[int, None, Annotated[int, #x]]',
            'Generator[int, None, Annotated[int, #x]]',
            ['Generator[int, None, Annotated[int, #x]]'],
        ),
    ],
)
def testGetReturnAnnotationToDocument(
        returnAnnoText: str | None,
        generatorAnnotationKind: GeneratorAnnotationKind | None,
        expectedAnnotation: str | None,
        expectedRawAnnotation: str | None,
        expectedDecomposed: list[str],
) -> None:
    """
    Verify the annotation that a Returns section should document: its text
    without quotes (to compare with the docstring), its text with quotes (to
    parse), and its elements (which numpy style can document one by one).
    """
    extracted = getReturnAnnotationToDocument(
        returnAnnotation=ReturnAnnotation(returnAnnoText),
        generatorAnnotationKind=generatorAnnotationKind,
    )
    assert extracted.annotation == expectedAnnotation
    assert extracted.rawAnnotation == expectedRawAnnotation
    assert extracted.decompose() == expectedDecomposed


@pytest.mark.parametrize(
    ('returnAnnoText', 'generatorAnnotationKind', 'expected'),
    [
        ('Generator[int]', GeneratorAnnotationKind.GENERATOR, ['int']),
        (
            'Generator[int, str]',
            GeneratorAnnotationKind.GENERATOR,
            ['int', 'str'],
        ),
        (
            'Generator[int, str, bool]',
            GeneratorAnnotationKind.GENERATOR,
            ['int', 'str', 'bool'],
        ),
        (
            'AsyncGenerator[int]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            ['int'],
        ),
        (
            'AsyncGenerator[int, str]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            ['int', 'str'],
        ),
    ],
)
def testExtractGeneratorOrAsyncGeneratorAnnotationArgs(
        returnAnnoText: str,
        generatorAnnotationKind: GeneratorAnnotationKind,
        expected: list[str],
) -> None:
    """Verify generator-like annotation args use the supplied kind's arity."""
    extracted = _extractGeneratorOrAsyncGeneratorAnnotationArgs(
        returnAnnoText,
        generatorAnnotationKind=generatorAnnotationKind,
    )
    assert [unparseName(arg) for arg in extracted] == expected


@pytest.mark.parametrize(
    ('returnAnnoText', 'generatorAnnotationKind', 'expectedError'),
    [
        (
            'Generator[int, str, bool, bytes]',
            GeneratorAnnotationKind.GENERATOR,
            ValueError,
        ),
        (
            'AsyncGenerator[int, str, bool]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            ValueError,
        ),
        (
            'AsyncGenerator[int, str, bool, bytes]',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            ValueError,
        ),
        ('Generator', GeneratorAnnotationKind.GENERATOR, TypeError),
        (
            'AsyncGenerator',
            GeneratorAnnotationKind.ASYNC_GENERATOR,
            TypeError,
        ),
    ],
)
def testExtractGeneratorOrAsyncGeneratorAnnotationArgsRaises(
        returnAnnoText: str,
        generatorAnnotationKind: GeneratorAnnotationKind,
        expectedError: type[Exception],
) -> None:
    """Verify generator-like arg extraction preserves invalid-shape errors."""
    with pytest.raises(expectedError):
        _extractGeneratorOrAsyncGeneratorAnnotationArgs(
            returnAnnoText,
            generatorAnnotationKind=generatorAnnotationKind,
        )


@pytest.mark.parametrize(
    ('returnAnnoText', 'expected'),
    [
        ('Generator[int]', ['int']),
        ('Generator[int, str]', ['int', 'str']),
        ('Generator[int, str, bool]', ['int', 'str', 'bool']),
        ('Generator[Dict[str, int]]', ['Dict[str, int]']),
    ],
)
def testExtractGeneratorAnnotationSubscriptArgs(
        returnAnnoText: str,
        expected: list[str],
) -> None:
    """Verify valid Generator arities are extracted as AST args."""
    extracted = _extractGeneratorAnnotationSubscriptArgs(returnAnnoText)
    assert [unparseName(arg) for arg in extracted] == expected


@pytest.mark.parametrize(
    ('returnAnnoText', 'expectedError'),
    [
        ('Generator[int, str, bool, bytes]', ValueError),
        ('Generator', TypeError),
    ],
)
def testExtractGeneratorAnnotationSubscriptArgsRaises(
        returnAnnoText: str,
        expectedError: type[Exception],
) -> None:
    """Verify Generator arg extraction rejects unsupported shapes."""
    with pytest.raises(expectedError):
        _extractGeneratorAnnotationSubscriptArgs(returnAnnoText)


@pytest.mark.parametrize(
    ('returnAnnoText', 'expected'),
    [
        ('AsyncGenerator[int]', ['int']),
        ('AsyncGenerator[int, str]', ['int', 'str']),
        ('AsyncGenerator[Dict[str, int]]', ['Dict[str, int]']),
    ],
)
def testExtractAsyncGeneratorAnnotationSubscriptArgs(
        returnAnnoText: str,
        expected: list[str],
) -> None:
    """Verify valid AsyncGenerator arities are extracted as AST args."""
    extracted = _extractAsyncGeneratorAnnotationSubscriptArgs(returnAnnoText)
    assert [unparseName(arg) for arg in extracted] == expected


@pytest.mark.parametrize(
    ('returnAnnoText', 'expectedError'),
    [
        ('AsyncGenerator[int, str, bool]', ValueError),
        ('AsyncGenerator[int, str, bool, bytes]', ValueError),
        ('AsyncGenerator', TypeError),
    ],
)
def testExtractAsyncGeneratorAnnotationSubscriptArgsRaises(
        returnAnnoText: str,
        expectedError: type[Exception],
) -> None:
    """Verify AsyncGenerator arg extraction rejects unsupported shapes."""
    with pytest.raises(expectedError):
        _extractAsyncGeneratorAnnotationSubscriptArgs(returnAnnoText)


@pytest.mark.parametrize(
    ('returnAnnoText', 'expected'),
    [
        ('Generator[int]', ['int']),
        ('Generator[int, str]', ['int', 'str']),
        ('Generator[Dict[str, int]]', ['Dict[str, int]']),
    ],
)
def testExtractAnnotationSubscriptArgs(
        returnAnnoText: str,
        expected: list[str],
) -> None:
    """Verify generic subscript args keep single, tuple, and nested forms."""
    extracted = _extractAnnotationSubscriptArgs(returnAnnoText)
    assert [unparseName(arg) for arg in extracted] == expected


@pytest.mark.parametrize(
    ('returnAnnoText', 'expectedError'),
    [
        ('Generator', TypeError),
        (None, TypeError),
    ],
)
def testExtractAnnotationSubscriptArgsRaises(
        returnAnnoText: str | None,
        expectedError: type[Exception],
) -> None:
    """Verify generic subscript arg extraction preserves parser errors."""
    with pytest.raises(expectedError):
        _extractAnnotationSubscriptArgs(returnAnnoText)


@pytest.mark.parametrize(
    ('returnAnnoText', 'expected'),
    [
        ('Generator[int]', 'int'),
        ('Generator[int, str]', '(int, str)'),
        ('Generator[Dict[str, int]]', 'Dict[str, int]'),
        ('Iterator[Annotated[int, "#x"]]', "Annotated[int, '#x']"),
        ("Iterator[Literal['a]', 'b']]", "Literal['a]', 'b']"),
        ('Generator[int, None, "MyClass"]', "(int, None, 'MyClass')"),
    ],
)
def testExtractAnnotationSubscriptSlice(
        returnAnnoText: str,
        expected: str,
) -> None:
    """Verify generic subscript slice extraction returns the raw AST slice."""
    extracted = _extractAnnotationSubscriptSlice(returnAnnoText)
    assert unparseName(extracted) == expected


@pytest.mark.parametrize(
    ('returnAnnoText', 'expectedError'),
    [
        ('Generator', TypeError),
        (None, TypeError),
        ('x = 1', TypeError),
        ('', IndexError),
        # Without their quotes, `#x]` is a comment and `'a]` is a string
        ('Iterator[Annotated[int, #x]]', SyntaxError),
        ("Iterator[Literal['a], b]]", SyntaxError),
        ('Iterator[int', SyntaxError),
    ],
)
def testExtractAnnotationSubscriptSliceRaises(
        returnAnnoText: str | None,
        expectedError: type[Exception],
) -> None:
    """Verify generic subscript slice extraction preserves parser errors."""
    with pytest.raises(expectedError):
        _extractAnnotationSubscriptSlice(returnAnnoText)


@pytest.mark.parametrize(
    ('funcArgs', 'docArgs', 'expected'),
    [
        # No args anywhere, so we expect the helper to return an empty ArgList
        # unchanged.
        pytest.param(
            ArgList([]),
            ArgList([]),
            ArgList([]),
            id='both-lists-empty',
        ),
        # Signature has *args but docstring omits it, so there is nothing to
        # convert and we still expect [].
        pytest.param(
            ArgList([Arg(name='*args', typeHint='')]),
            ArgList([]),
            ArgList([]),
            id='signature-has-star-docstring-omits-it',
        ),
        # Docstring documents a non-star arg not present in signature, so we
        # expect it to remain as-is.
        pytest.param(
            ArgList([]),
            ArgList([Arg(name='args', typeHint='int')]),
            ArgList([Arg(name='args', typeHint='int')]),
            id='docstring-only-entries-non-starred',
        ),
        # Docstring already uses **args while signature only has *args, so
        # `expected` keeps the doc entries untouched.
        pytest.param(
            ArgList([Arg(name='*args', typeHint='int')]),
            ArgList([Arg(name='**args', typeHint='int')]),
            ArgList([Arg(name='**args', typeHint='int')]),
            id='docstring-uses-more-stars-than-signature-int',
        ),
        # Same mismatched stars as above but with tuple hints; `expected` again
        # preserves the doc entries.
        pytest.param(
            ArgList([Arg(name='*args', typeHint='tuple[int, ...]')]),
            ArgList([Arg(name='**args', typeHint='tuple[int, ...]')]),
            ArgList([Arg(name='**args', typeHint='tuple[int, ...]')]),
            id='docstring-uses-more-stars-than-signature-tuple',
        ),
        # Docstring has args/kwargs without leading stars, so `expected` shows
        # them rewritten to *args/**kwargs.
        pytest.param(
            ArgList([
                Arg(name='*args', typeHint='Tuple[int, ...]'),
                Arg(name='**kwargs', typeHint='dict[str, str]'),
                Arg(name='param', typeHint='float'),
            ]),
            ArgList([
                Arg(name='args', typeHint='Tuple[int, ...]'),
                Arg(name='kwargs', typeHint='dict[str, str]'),
                Arg(name='param', typeHint='float'),
            ]),
            ArgList([
                Arg(name='*args', typeHint='Tuple[int, ...]'),
                Arg(name='**kwargs', typeHint='dict[str, str]'),
                Arg(name='param', typeHint='float'),
            ]),
            id='docstring-missing-stars-for-both-args-and-kwargs',
        ),
        # Normal positional parameters do not involve varargs, so `expected`
        # mirrors the doc inputs exactly.
        pytest.param(
            ArgList([
                Arg(name='param', typeHint='int'),
                Arg(name='param2', typeHint='str'),
            ]),
            ArgList([
                Arg(name='param', typeHint='int'),
                Arg(name='param2', typeHint='str'),
            ]),
            ArgList([
                Arg(name='param', typeHint='int'),
                Arg(name='param2', typeHint='str'),
            ]),
            id='no-varargs-anywhere',
        ),
        # Docstring already uses the correct starred names, so `expected` stays
        # identical.
        pytest.param(
            ArgList([
                Arg(name='*args', typeHint=''),
                Arg(name='**kwargs', typeHint=''),
            ]),
            ArgList([
                Arg(name='*args', typeHint='Any'),
                Arg(name='**kwargs', typeHint='Any'),
            ]),
            ArgList([
                Arg(name='*args', typeHint='Any'),
                Arg(name='**kwargs', typeHint='Any'),
            ]),
            id='docstring-already-has-correct-stars',
        ),
        # Signature itself has oddly prefixed kwargs, and we expect the helper
        # to leave doc entries unchanged.
        pytest.param(
            ArgList([
                Arg(name='*args', typeHint=''),
                Arg(name='***********kwargs', typeHint=''),
            ]),
            ArgList([
                Arg(name='*args', typeHint='Any'),
                Arg(name='**kwargs', typeHint='Any'),
            ]),
            ArgList([
                Arg(name='*args', typeHint='Any'),
                Arg(name='**kwargs', typeHint='Any'),
            ]),
            id='signature-varargs-already-overstarred',
        ),
        # Signature has extra stars while docstring provides non-starred names,
        # so `expected` mirrors signature (overstarred), even if this is odd.
        pytest.param(
            ArgList([
                Arg(name='*****args', typeHint=''),
                Arg(name='***********kwargs', typeHint=''),
            ]),
            ArgList([
                Arg(name='args', typeHint='Any'),
                Arg(name='kwargs', typeHint='Any'),
            ]),
            ArgList([
                Arg(name='*****args', typeHint='Any'),
                Arg(name='***********kwargs', typeHint='Any'),
            ]),
            id='docstring-missing-stars-but-signature-overstarred',
        ),
    ],
)
def testAddStarsToDocstringArgsWhenApplicable(
        funcArgs: ArgList,
        docArgs: ArgList,
        expected: ArgList,
) -> None:
    normalized = addStarsToDocstringArgsWhenApplicable(
        docArgs=docArgs,
        funcArgs=funcArgs,
    )

    assert normalized.infoList == expected.infoList


@pytest.mark.parametrize(
    ('docArgs', 'argNames', 'expectedDocArgs'),
    [
        pytest.param(
            ['a: int, default=3'],
            frozenset({'a'}),
            ['a: int'],
            id='any-docstring-default-is-removed',
        ),
        pytest.param(
            ['a: int'],
            frozenset({'a'}),
            ['a: int'],
            id='no-docstring-default',
        ),
        pytest.param(
            ['a: str, default=3'],
            frozenset({'a'}),
            ['a: str'],
            id='type-mismatch-is-kept',
        ),
        # Only `b`'s default in the code is the `...` placeholder, so only its
        # documented default is removed, and only its type is compared later.
        # `a` has a real default, so its documented default is kept, and the
        # later comparison still catches it if it's wrong.
        pytest.param(
            ['a: int, default=3', 'b: int, default=1'],
            frozenset({'b'}),
            ['a: int, default=3', 'b: int'],
            id='only-placeholder-defaults-are-removed',
        ),
        pytest.param(
            ['a: int, optional'],
            frozenset({'a'}),
            ['a: int, optional'],
            id='optional-is-not-a-default',
        ),
        pytest.param(
            ['a: int, default=3'],
            frozenset(),
            ['a: int, default=3'],
            id='no-placeholder-defaults',
        ),
        # Untyped args: there's no type before `, default=`
        pytest.param(
            ['a: , default=3'],
            frozenset({'a'}),
            ['a: '],
            id='untyped-docstring-default',
        ),
        pytest.param(
            ['a: ,  default = 3'],
            frozenset({'a'}),
            ['a: '],
            id='untyped-docstring-default-with-spaces',
        ),
        pytest.param(
            ['a: '],
            frozenset({'a'}),
            ['a: '],
            id='untyped-no-docstring-default',
        ),
        # Backticks wrapping the type and the default together
        pytest.param(
            ['a: ``int, default=...``'],
            frozenset({'a'}),
            ['a: int'],
            id='double-backticks-placeholder-default',
        ),
        pytest.param(
            ['a: ``int, default=3``'],
            frozenset({'a'}),
            ['a: int'],
            id='double-backticks-real-default',
        ),
        pytest.param(
            ['a: `int, default=3`'],
            frozenset({'a'}),
            ['a: int'],
            id='single-backticks-real-default',
        ),
        pytest.param(
            ["a: ``Annotated[int, 'units, default=3'], default=5``"],
            frozenset({'a'}),
            ["a: Annotated[int, 'units, default=3']"],
            id='double-backticks-annotated-type',
        ),
        pytest.param(
            ['a: ``int``'],
            frozenset({'a'}),
            ['a: ``int``'],  # type comparison removes the backticks later
            id='double-backticks-no-docstring-default',
        ),
        # Docstring types that aren't valid Python before `, default=` are left
        # unchanged, so the type comparison reports them later
        pytest.param(
            ["a: Literal['unterminated, default=3"],
            frozenset({'a'}),
            ["a: Literal['unterminated, default=3"],
            id='malformed-quote',
        ),
        pytest.param(
            ['a: list[int, default=3'],
            frozenset({'a'}),
            ['a: list[int, default=3'],
            id='malformed-bracket',
        ),
        pytest.param(
            ['a: list[int), default=3'],
            frozenset({'a'}),
            ['a: list[int), default=3'],
            id='malformed-mismatched-brackets',
        ),
        pytest.param(
            ['a: int], default=3'],
            frozenset({'a'}),
            ['a: int], default=3'],
            id='malformed-extra-bracket',
        ),
        pytest.param(
            ['a: int +, default=3'],
            frozenset({'a'}),
            ['a: int +, default=3'],
            id='malformed-incomplete-expression',
        ),
        pytest.param(
            ['a: list[\n int\n]\n  str, default=3'],
            frozenset({'a'}),
            ['a: list[\n int\n]\n  str, default=3'],
            id='malformed-indentation',
        ),
    ],
)
def testRemoveDocstringDefaults(
        docArgs: list[str],
        argNames: frozenset[str],
        expectedDocArgs: list[str],
) -> None:
    """
    Test that removeDocstringDefaults() removes the documented defaults of the
    given args (the ones whose default in the code is the ``...`` placeholder),
    so that only the types are compared. Other args are left unchanged, and so
    is a docstring type that isn't valid Python.
    """

    def toArgList(args: list[str]) -> ArgList:
        return ArgList([
            Arg(name=_.split(': ', 1)[0], typeHint=_.split(': ', 1)[1])
            for _ in args
        ])

    newDocArgs = removeDocstringDefaults(
        docArgs=toArgList(docArgs),
        argNames=argNames,
    )
    # Compare the text, because `Arg` equality is lenient about type hints
    assert [str(_) for _ in newDocArgs.infoList] == expectedDocArgs


@pytest.mark.parametrize(
    ('placeholderDefaultNames', 'expected'),
    [
        (frozenset(), ['a: int, default=...', 'b: int, default=3', 'c: int']),
        (frozenset({'a'}), ['a: int', 'b: int, default=3', 'c: int']),
    ],
)
def testExtractClassAttributesFromNodeLeavesOutPlaceholderDefaults(
        placeholderDefaultNames: frozenset[str],
        expected: list[str],
) -> None:
    """
    Test that extractClassAttributesFromNode() doesn't add the defaults of the
    class attributes in ``placeholderDefaultNames`` to their type hints. Other
    defaults are still added.
    """
    node = ast.parse(
        dedent("""
            class A:
                a: int = ...
                b: int = 3
                c: int
        """)
    ).body[0]
    assert isinstance(node, ast.ClassDef)
    classAttributes = extractClassAttributesFromNode(
        node=node,
        ignorePrivateClassAttributes=False,
        ignoreUnderscoreOnlyClassAttributes=False,
        ignoreSpecialDunderClassAttributes=False,
        treatPropertyMethodsAsClassAttrs=False,
        onlyAttrsWithClassVarAreTreatedAsClassAttrs=False,
        checkArgDefaults=True,
        placeholderDefaultNames=placeholderDefaultNames,
    )
    assert [str(_) for _ in classAttributes.infoList] == expected


@pytest.mark.parametrize(
    'typeHint',
    [
        "Annotated[int, 'units, default=3']",
        'Literal["text, default=3"]',
        r"Annotated[int, 'can\'t, default=3']",
        r'Literal["quoted \"value\", default=3"]',
        "Annotated[int, '''units, default=3''']",
        "Annotated[int, {'label': 'units, default=3'}]",
        "Annotated[int, metadata(label='units', default=3)]",
        "tuple[Annotated[int, 'units, default=3'], Callable[[int, str], str]]",
        "tuple[\n    int,\n    Literal['text, default=3'],\n]",
        pytest.param('', id='untyped'),
    ],
)
@pytest.mark.parametrize(
    'docDefault',
    [
        '',
        ', default=...',
        ', default = 5',
        ',\n\tdefault\t= arbitrary text',
        ', default=[unclosed',
        ", default='unclosed",
    ],
)
def testPlaceholderDefaultsPreserveAnnotations(
        typeHint: str,
        docDefault: str,
) -> None:
    """
    Test that removeDocstringDefaults() only removes the outer default. Text
    such as ``default=3`` inside the type itself (in ``Annotated`` metadata or
    a ``Literal`` string, for example) is kept, whatever form the documented
    default takes. Also test that the input list isn't modified.
    """
    docArgs = ArgList([Arg(name='a', typeHint=typeHint + docDefault)])
    newDocArgs = removeDocstringDefaults(
        docArgs=docArgs,
        argNames=frozenset({'a'}),
    )
    assert newDocArgs.infoList[0].typeHint == typeHint
    assert docArgs.infoList[0].typeHint == typeHint + docDefault


@pytest.mark.parametrize(
    ('typeHint', 'expected'),
    [
        ('int, default=3', 'int'),
        ('int , default = 3', 'int'),
        (', default=3', ''),
        ('``int, default=3``', 'int'),
        ('`int, default=3`', 'int'),
        (
            "Annotated[int, 'units, default=3'], default=5",
            "Annotated[int, 'units, default=3']",
        ),
        # No outer default: unchanged, including the backticks
        ('int', 'int'),
        ('``int``', '``int``'),
        (
            "Annotated[int, 'units, default=3']",
            "Annotated[int, 'units, default=3']",
        ),
        # Not valid Python before `, default=`: unchanged
        ('list of int, default=3', 'list of int, default=3'),
        ('list[int, default=3', 'list[int, default=3'),
        # TODO: Recognize other ways of writing a default, so that these are
        #  removed too. For now, only `, default=` starts a default (see
        #  docs/style_deviations.md), so these are unchanged. See:
        #  https://github.com/jsh9/pydoclint/issues/336
        ('int, default is 3', 'int, default is 3'),
        ('int, default: 3', 'int, default: 3'),
        ('int, default 3', 'int, default 3'),
        ('int default=3', 'int default=3'),  # no comma before `default`
    ],
)
def testRemoveDocstringDefault(typeHint: str, expected: str) -> None:
    assert _removeDocstringDefault(typeHint) == expected


@pytest.mark.parametrize(
    (
        'docArgs',
        'argTypeHintsInSignature',
        'argTypeHintsInDocstring',
        'compareDefaultsWithoutTypes',
        'placeholderDefaultNames',
        'argNamesInEachDoc105',
    ),
    [
        # Types and defaults differ: with both type-hint options on, the whole
        # type hints are compared
        (
            ArgList([
                Arg('a', 'list of int'),
                Arg('b', 'float, default=4'),
                Arg('c', ', default=1'),
            ]),
            True,
            True,
            True,
            frozenset(),
            ['a, b, c'],
        ),
        # With either type-hint option off, only the defaults are compared
        (
            ArgList([
                Arg('a', 'list of int'),
                Arg('b', 'float, default=4'),
                Arg('c', ', default=1'),
            ]),
            False,
            True,
            True,
            frozenset(),
            ['b'],
        ),
        (
            ArgList([
                Arg('a', 'list of int'),
                Arg('b', 'float, default=4'),
                Arg('c', ', default=1'),
            ]),
            True,
            False,
            True,
            frozenset(),
            ['b'],
        ),
        (
            ArgList([
                Arg('a', 'list of int, default=None'),
                Arg('b', 'float'),
                Arg('c', ', default=1'),
            ]),
            False,
            False,
            True,
            frozenset(),
            ['a, b'],
        ),
        # ... unless that's turned off (as without --check-arg-defaults)
        (
            ArgList([
                Arg('a', 'list of int'),
                Arg('b', 'float, default=4'),
                Arg('c', ', default=1'),
            ]),
            False,
            True,
            False,
            frozenset(),
            [],
        ),
        # Placeholder defaults are not compared
        (
            ArgList([
                Arg('a', 'list of int'),
                Arg('b', 'float, default=4'),
                Arg('c', ', default=1'),
            ]),
            False,
            False,
            True,
            frozenset({'b'}),
            [],
        ),
        # Matching defaults
        (
            ArgList([
                Arg('a', 'list of int'),
                Arg('b', 'float, default=3'),
                Arg('c', ', default=1  # noqa'),
            ]),
            False,
            True,
            True,
            frozenset(),
            [],
        ),
    ],
)
def testCheckNameOrderAndTypeHintsOfDocArgsAgainstCodeArgs(
        docArgs: ArgList,
        argTypeHintsInSignature: bool,
        argTypeHintsInDocstring: bool,
        compareDefaultsWithoutTypes: bool,
        placeholderDefaultNames: frozenset[str],
        argNamesInEachDoc105: list[str],
) -> None:
    """
    Test checkNameOrderAndTypeHintsOfDocArgsAgainstCodeArgs().

    That function compares the args documented in a docstring with the args in
    the code (the function signature). It reports wrong arg names (DOC103),
    wrong order (DOC104), and type hints that don't match (DOC105). With
    ``compareDefaultsWithoutTypes``, it still compares the default values when
    the type-hint options turn off the comparison of types.

    Here the arg names and their order always match, so this tests which args
    are listed in DOC105. ``argNamesInEachDoc105`` has the arg names listed in
    each DOC105 that is expected.
    """
    # The args in the signature: `a` has no type and no default, `b` has a
    # default but no type, and `c` has both
    codeArgs = ArgList([
        Arg('a', ''),
        Arg('b', ', default=3'),
        Arg('c', 'int, default=1'),
    ])
    violations: list[Violation] = []
    checkNameOrderAndTypeHintsOfDocArgsAgainstCodeArgs(
        docArgs=docArgs,
        codeArgs=codeArgs,
        violations=violations,
        codeArgsAreClassAttributes=False,
        violationForOrderMismatch=Violation(code=104, line=1),
        violationForTypeHintMismatch=Violation(code=105, line=1),
        shouldCheckArgOrder=True,
        argTypeHintsInSignature=argTypeHintsInSignature,
        argTypeHintsInDocstring=argTypeHintsInDocstring,
        compareDefaultsWithoutTypes=compareDefaultsWithoutTypes,
        placeholderDefaultNames=placeholderDefaultNames,
        requireInlineClassVarDocs=False,
        lineNum=1,
        msgPrefix='',
    )
    assert [str(_) for _ in violations] == [
        f'DOC105: {VIOLATION_CODES[105]} {_}' for _ in argNamesInEachDoc105
    ]


@pytest.mark.parametrize(
    (
        'shouldCheckArgOrder',
        'argTypeHintsInSignature',
        'argTypeHintsInDocstring',
        'compareDefaultsWithoutTypes',
        'placeholderDefaultNames',
        'expectedViolations',
    ),
    [
        # Both type-hint options on: the whole type hints are compared
        (
            True,
            True,
            True,
            True,
            frozenset(),
            [
                f'DOC104: {VIOLATION_CODES[104]}',
                f'DOC105: {VIOLATION_CODES[105]} a, b',
            ],
        ),
        # A type-hint option off: only the defaults are compared
        (
            True,
            False,
            True,
            True,
            frozenset(),
            [
                f'DOC104: {VIOLATION_CODES[104]}',
                f'DOC105: {VIOLATION_CODES[105]} b',
            ],
        ),
        (
            True,
            True,
            False,
            True,
            frozenset(),
            [
                f'DOC104: {VIOLATION_CODES[104]}',
                f'DOC105: {VIOLATION_CODES[105]} b',
            ],
        ),
        (
            True,
            False,
            False,
            True,
            frozenset(),
            [
                f'DOC104: {VIOLATION_CODES[104]}',
                f'DOC105: {VIOLATION_CODES[105]} b',
            ],
        ),
        # ... and the placeholder default of `b` (in a stub) isn't compared
        (
            True,
            False,
            True,
            True,
            frozenset({'b'}),
            [f'DOC104: {VIOLATION_CODES[104]}'],
        ),
        # Without comparing defaults either, only the order is reported (#325)
        (
            True,
            False,
            True,
            False,
            frozenset(),
            [f'DOC104: {VIOLATION_CODES[104]}'],
        ),
        (
            True,
            False,
            False,
            False,
            frozenset(),
            [f'DOC104: {VIOLATION_CODES[104]}'],
        ),
        # Without checking the order, DOC104 isn't reported
        (
            False,
            False,
            True,
            True,
            frozenset(),
            [f'DOC105: {VIOLATION_CODES[105]} b'],
        ),
        (
            False,
            True,
            True,
            True,
            frozenset(),
            [f'DOC105: {VIOLATION_CODES[105]} a, b'],
        ),
    ],
)
def testCheckNameOrderAndTypeHintsOfDocArgsAgainstCodeArgs_differentOrder(
        shouldCheckArgOrder: bool,
        argTypeHintsInSignature: bool,
        argTypeHintsInDocstring: bool,
        compareDefaultsWithoutTypes: bool,
        placeholderDefaultNames: frozenset[str],
        expectedViolations: list[str],
) -> None:
    """
    Test checkNameOrderAndTypeHintsOfDocArgsAgainstCodeArgs() when the
    docstring lists the args in a different order from the signature.

    The order gets DOC104 (if ``shouldCheckArgOrder``), and the type hints are
    checked for DOC105 just as when the order is right: whole type hints with
    both type-hint options on, otherwise only the defaults (if
    ``compareDefaultsWithoutTypes``), except for ``placeholderDefaultNames``.
    """
    # The args in the signature: `a` has no type and no default, `b` has a
    # default but no type, and `c` has both
    codeArgs = ArgList([
        Arg('a', ''),
        Arg('b', ', default=3'),
        Arg('c', 'int, default=1'),
    ])
    # In reverse order: `a` has a type, `b` has a type and a wrong default, and
    # `c` matches
    docArgs = ArgList([
        Arg('c', 'int, default=1'),
        Arg('b', 'float, default=4'),
        Arg('a', 'list of int'),
    ])
    violations: list[Violation] = []
    checkNameOrderAndTypeHintsOfDocArgsAgainstCodeArgs(
        docArgs=docArgs,
        codeArgs=codeArgs,
        violations=violations,
        codeArgsAreClassAttributes=False,
        violationForOrderMismatch=Violation(code=104, line=1),
        violationForTypeHintMismatch=Violation(code=105, line=1),
        shouldCheckArgOrder=shouldCheckArgOrder,
        argTypeHintsInSignature=argTypeHintsInSignature,
        argTypeHintsInDocstring=argTypeHintsInDocstring,
        compareDefaultsWithoutTypes=compareDefaultsWithoutTypes,
        placeholderDefaultNames=placeholderDefaultNames,
        requireInlineClassVarDocs=False,
        lineNum=1,
        msgPrefix='',
    )
    assert [str(_) for _ in violations] == expectedViolations


@pytest.mark.parametrize(
    ('ignorePriv', 'treatProp', 'expected'),
    [
        (
            False,
            True,
            ArgList([
                Arg(name='a1', typeHint=''),
                Arg(name='attr1', typeHint='int'),
                Arg(name='attr2', typeHint='float'),
                Arg(name='attr3', typeHint=''),
                Arg(name='attr4', typeHint=''),
                Arg(name='attr5', typeHint=''),
                Arg(name='attr6', typeHint=''),
                Arg(name='attr7', typeHint=''),
                Arg(name='attr8', typeHint=''),
                Arg(name='attr9', typeHint=''),
                Arg(name='attr10', typeHint=''),
                Arg(name='attr11', typeHint=''),
                Arg(name='attr12', typeHint='bool'),
                Arg(name='a13', typeHint=''),
                Arg(name='a14', typeHint=''),
                Arg(name='a15', typeHint=''),
                Arg(name='a16', typeHint=''),
                Arg(name='a17', typeHint=''),
                Arg(name='a18', typeHint=''),
                Arg(name='a19', typeHint=''),
                Arg(name='a20', typeHint=''),
                Arg(name='a21', typeHint=''),
                Arg(name='_privAttr1', typeHint='int'),
                Arg(name='prop1', typeHint='float | str | dict | None'),
                Arg(name='_privProp', typeHint='str'),
            ]),
        ),
        (
            True,
            False,
            ArgList([
                Arg(name='a1', typeHint=''),
                Arg(name='attr1', typeHint='int'),
                Arg(name='attr2', typeHint='float'),
                Arg(name='attr3', typeHint=''),
                Arg(name='attr4', typeHint=''),
                Arg(name='attr5', typeHint=''),
                Arg(name='attr6', typeHint=''),
                Arg(name='attr7', typeHint=''),
                Arg(name='attr8', typeHint=''),
                Arg(name='attr9', typeHint=''),
                Arg(name='attr10', typeHint=''),
                Arg(name='attr11', typeHint=''),
                Arg(name='attr12', typeHint='bool'),
                Arg(name='a13', typeHint=''),
                Arg(name='a14', typeHint=''),
                Arg(name='a15', typeHint=''),
                Arg(name='a16', typeHint=''),
                Arg(name='a17', typeHint=''),
                Arg(name='a18', typeHint=''),
                Arg(name='a19', typeHint=''),
                Arg(name='a20', typeHint=''),
                Arg(name='a21', typeHint=''),
            ]),
        ),
        (
            False,
            False,
            ArgList([
                Arg(name='a1', typeHint=''),
                Arg(name='attr1', typeHint='int'),
                Arg(name='attr2', typeHint='float'),
                Arg(name='attr3', typeHint=''),
                Arg(name='attr4', typeHint=''),
                Arg(name='attr5', typeHint=''),
                Arg(name='attr6', typeHint=''),
                Arg(name='attr7', typeHint=''),
                Arg(name='attr8', typeHint=''),
                Arg(name='attr9', typeHint=''),
                Arg(name='attr10', typeHint=''),
                Arg(name='attr11', typeHint=''),
                Arg(name='attr12', typeHint='bool'),
                Arg(name='a13', typeHint=''),
                Arg(name='a14', typeHint=''),
                Arg(name='a15', typeHint=''),
                Arg(name='a16', typeHint=''),
                Arg(name='a17', typeHint=''),
                Arg(name='a18', typeHint=''),
                Arg(name='a19', typeHint=''),
                Arg(name='a20', typeHint=''),
                Arg(name='a21', typeHint=''),
                Arg(name='_privAttr1', typeHint='int'),
            ]),
        ),
        (
            True,
            True,
            ArgList([
                Arg(name='a1', typeHint=''),
                Arg(name='attr1', typeHint='int'),
                Arg(name='attr2', typeHint='float'),
                Arg(name='attr3', typeHint=''),
                Arg(name='attr4', typeHint=''),
                Arg(name='attr5', typeHint=''),
                Arg(name='attr6', typeHint=''),
                Arg(name='attr7', typeHint=''),
                Arg(name='attr8', typeHint=''),
                Arg(name='attr9', typeHint=''),
                Arg(name='attr10', typeHint=''),
                Arg(name='attr11', typeHint=''),
                Arg(name='attr12', typeHint='bool'),
                Arg(name='a13', typeHint=''),
                Arg(name='a14', typeHint=''),
                Arg(name='a15', typeHint=''),
                Arg(name='a16', typeHint=''),
                Arg(name='a17', typeHint=''),
                Arg(name='a18', typeHint=''),
                Arg(name='a19', typeHint=''),
                Arg(name='a20', typeHint=''),
                Arg(name='a21', typeHint=''),
                Arg(name='prop1', typeHint='float | str | dict | None'),
            ]),
        ),
    ],
)
def testExtractClassAttributesFromNode(
        ignorePriv: bool,
        treatProp: bool,
        expected: ArgList,
) -> None:
    code: str = """
class MyClass:
    a1 = 1
    attr1: int = 1
    attr2: float = 1.0
    attr3, attr4, attr5 = 1, 2, 3
    attr6 = attr7 = attr8 = attr9 = attr10 = -1
    attr11 = attr1 == 2
    attr12: bool = attr1 == 2
    a13, a14, a15 = a16, a17, a18 = a19, a20, a21 = (1, 2), 3, 4
    _privAttr1: int = 12345

    @property
    def prop1(self) -> float | str | dict | None:
        return 2.2

    @property
    def _privProp(self) -> str:
        return 'secret'

    def nonProperty(self) -> int:
        return 1
"""
    parsed = ast.parse(code)
    extracted: ArgList = extractClassAttributesFromNode(
        node=parsed.body[0],
        ignorePrivateClassAttributes=ignorePriv,
        ignoreUnderscoreOnlyClassAttributes=True,
        ignoreSpecialDunderClassAttributes=True,
        treatPropertyMethodsAsClassAttrs=treatProp,
        onlyAttrsWithClassVarAreTreatedAsClassAttrs=False,
        checkArgDefaults=False,
    )
    assert extracted == expected


@pytest.mark.parametrize(
    (
        'ignorePrivateClassAttributes',
        'ignoreUnderscoreOnlyClassAttributes',
        'ignoreSpecialDunderClassAttributes',
        'expectedNames',
    ),
    [
        (True, True, True, ['public']),
        (
            True,
            True,
            False,
            ['public', '__slots__', '__hash__', '__match_args__'],
        ),
        (True, False, True, ['public', '_', '__']),
        (
            True,
            False,
            False,
            ['public', '_', '__', '__slots__', '__hash__', '__match_args__'],
        ),
        (False, True, True, ['public', '_private']),
        (
            False,
            True,
            False,
            ['public', '_private', '__slots__', '__hash__', '__match_args__'],
        ),
        (False, False, True, ['public', '_private', '_', '__']),
        (
            False,
            False,
            False,
            [
                'public',
                '_private',
                '_',
                '__',
                '__slots__',
                '__hash__',
                '__match_args__',
            ],
        ),
    ],
)
def testExtractClassAttributesFromNodeNameCategoryOptions(
        ignorePrivateClassAttributes: bool,
        ignoreUnderscoreOnlyClassAttributes: bool,
        ignoreSpecialDunderClassAttributes: bool,
        expectedNames: list[str],
) -> None:
    """Ensure class-attribute extraction applies every name category."""
    parsed = ast.parse(
        dedent(
            """
            class MyClass:
                public: int
                _private: str
                _: bool
                __: float
                __slots__: tuple[str, ...]
                __hash__ = None
                __match_args__: tuple[str, ...]
            """
        )
    )
    extracted = extractClassAttributesFromNode(
        node=parsed.body[0],
        ignorePrivateClassAttributes=ignorePrivateClassAttributes,
        ignoreUnderscoreOnlyClassAttributes=(
            ignoreUnderscoreOnlyClassAttributes
        ),
        ignoreSpecialDunderClassAttributes=ignoreSpecialDunderClassAttributes,
        treatPropertyMethodsAsClassAttrs=False,
        onlyAttrsWithClassVarAreTreatedAsClassAttrs=False,
        checkArgDefaults=False,
    )
    assert [arg.name for arg in extracted.infoList] == expectedNames


@pytest.mark.parametrize(
    ('onlyAttrsWithClassVarAreTreatedAsClassAttrs', 'expected'),
    [
        (
            True,
            ArgList([
                Arg(name='a', typeHint='int'),
                Arg(name='c', typeHint='str'),
            ]),
        ),
        (
            False,
            ArgList([
                Arg(name='a', typeHint='ClassVar[int]'),
                Arg(name='b', typeHint='bool'),
                Arg(name='c', typeHint='ClassVar[str]'),
                Arg(name='d', typeHint='float'),
            ]),
        ),
    ],
)
def testExtractClassAttributesFromNode_ClassVarOnly(
        onlyAttrsWithClassVarAreTreatedAsClassAttrs: bool,
        expected: ArgList,
) -> None:
    code: str = """
from typing import ClassVar

class MyClass:
    a: ClassVar[int]
    b: bool
    c: ClassVar[str]
    d: float = 1.0
"""
    parsed = ast.parse(code)
    extracted: ArgList = extractClassAttributesFromNode(
        node=parsed.body[1],
        ignorePrivateClassAttributes=True,
        ignoreUnderscoreOnlyClassAttributes=True,
        ignoreSpecialDunderClassAttributes=True,
        treatPropertyMethodsAsClassAttrs=False,
        onlyAttrsWithClassVarAreTreatedAsClassAttrs=(
            onlyAttrsWithClassVarAreTreatedAsClassAttrs
        ),
        checkArgDefaults=False,
    )
    assert extracted == expected


src1 = '''
class SimpleInlineDoc:
    """A class for testing and experimenting with code snippets."""

    field1 = 5
    """Inline documentation for classvar."""
'''

src2 = '''
class InlineDocAfter:
    """Another class for testing."""

    field1: int = 10
    """int: Inline documentation for classvar."""

    field2: str
    """str: Inline documentation for an instance variable."""

    field3: int = 5
    """int: Inline documentation for another classvar."""
'''

src3 = '''
class MixedAttributeDoc:
    """
    A class with mixed attribute documentation styles.

    {attribute_documentation}Documentation for field2 using the attribute directive.
    """

    field1: int = 42
    """int: Documentation for field1 placed after the declaration."""

    field2: str = "str"
'''

sphinx_attr_doc = '.. attribute :: field2\n   \n:type: str\n'
google_attr_doc = 'Attributes:\n\tfield2 (str): '
# the Parameters section is required in numpy style for attribute docs
# even if it is empty
numpy_attr_doc = (
    'Parameters\n----------\n\nAttributes\n----------\nfield2 : str\n\t'
)


@pytest.mark.parametrize(
    ('src', 'style', 'attribute_documentation', 'expected_violations'),
    [
        (src1, 'sphinx', None, []),
        (src1, 'google', None, []),
        (src1, 'numpy', None, []),
        (src2, 'sphinx', None, []),
        (src2, 'google', None, []),
        (src2, 'numpy', None, []),
        (
            src3,
            'sphinx',
            sphinx_attr_doc,
            [607],
        ),
        (
            src3,
            'google',
            google_attr_doc,
            [607],
        ),
        (
            src3,
            'numpy',
            numpy_attr_doc,
            [607],
        ),
    ],
)
@pytest.mark.parametrize('argTypeHintsInDocstring', [True, False])
def testRequireInlineClassvarDocs(
        src: str,
        style: str,
        attribute_documentation: str | None,
        argTypeHintsInDocstring: bool,
        expected_violations: list[int],
) -> None:
    final_src = src.format(
        attribute_documentation=attribute_documentation or ''
    )
    parsed = ast.parse(final_src)
    node = parsed.body[0]
    assert isinstance(node, ast.ClassDef)

    violations: list[Violation] = []
    attrs = getDocumentedAndCodeClassArgLists(
        node=node,
        style=style,
        ignorePrivateClassAttributes=True,
        ignoreUnderscoreOnlyClassAttributes=True,
        ignoreSpecialDunderClassAttributes=True,
        treatPropertyMethodsAsClassAttributes=False,
        onlyAttrsWithClassVarAreTreatedAsClassAttrs=False,
        checkArgDefaults=False,
        violations=violations,
        skipCheckingShortDocstrings=False,
        requireInlineClassVarDocs=True,
        argTypeHintsInDocstring=argTypeHintsInDocstring,
    )
    assert attrs is not None
    assert [v.code for v in violations] == expected_violations


expected_src1 = [Arg(name='field1', typeHint='')]
expected_src2 = [
    Arg(name='field1', typeHint='int'),
    Arg(name='field2', typeHint='str'),
    Arg(name='field3', typeHint='int'),
]
expected_doc_src3 = [Arg(name='field1', typeHint='int')]
expected_code_src3 = [
    Arg(name='field1', typeHint='int'),
    Arg(name='field2', typeHint='str'),
]

src4 = '''
class DocstringMismatch:
    """A class where some of the inline docstrings are missing."""

    field1: int = 42

    field2: str = "str"
    """Documentation for field2"""
'''

src5 = '''
class DocstringTypeMismatch:
    """A class where the inline docstring types do not match the annotation."""

    field1: int = 42
    """str: This field is actually a string, not an int."""
'''

src4_expected_doc = [Arg(name='field2', typeHint='')]
src4_expected_code = [
    Arg(name='field1', typeHint='int'),
    Arg(name='field2', typeHint='str'),
]
src5_expected_doc = [Arg(name='field1', typeHint='str')]
src5_expected_code = [Arg(name='field1', typeHint='int')]


@pytest.mark.parametrize(
    (
        'src',
        'style',
        'attribute_documentation',
        'expected_docargs',
        'expected_codeargs',
        'expected_violations',
    ),
    [
        (
            src1,
            'sphinx',
            None,
            expected_src1,
            expected_src1,
            [],
        ),
        (
            src1,
            'google',
            None,
            expected_src1,
            expected_src1,
            [],
        ),
        (
            src1,
            'numpy',
            None,
            expected_src1,
            expected_src1,
            [],
        ),
        (src2, 'sphinx', None, expected_src2, expected_src2, []),
        (src2, 'google', None, expected_src2, expected_src2, []),
        (src2, 'numpy', None, expected_src2, expected_src2, []),
        (
            src3,
            'sphinx',
            sphinx_attr_doc,
            expected_doc_src3,
            expected_code_src3,
            # expect DOC607 because inline docs are required in this mode
            [607],
        ),
        (
            src3,
            'google',
            google_attr_doc,
            expected_doc_src3,
            expected_code_src3,
            [607],
        ),
        (
            src3,
            'numpy',
            numpy_attr_doc,
            expected_doc_src3,
            expected_code_src3,
            [607],
        ),
        (
            src4,
            'sphinx',
            None,
            src4_expected_doc,
            src4_expected_code,
            [],
        ),
        (
            src4,
            'google',
            None,
            src4_expected_doc,
            src4_expected_code,
            [],
        ),
        (
            src4,
            'numpy',
            None,
            src4_expected_doc,
            src4_expected_code,
            [],
        ),
        (
            src5,
            'sphinx',
            None,
            src5_expected_doc,
            src5_expected_code,
            # a violation is not thrown at this level for mismatched types
            [],
        ),
        (
            src5,
            'google',
            None,
            src5_expected_doc,
            src5_expected_code,
            # a violation is not thrown at this level for mismatched types
            [],
        ),
        (
            src5,
            'numpy',
            None,
            src5_expected_doc,
            src5_expected_code,
            # a violation is not thrown at this level for mismatched types
            [],
        ),
    ],
)
def testGetDocumentedAndCodeClassArgListsWithInlineClassVarDocs(
        src: str,
        style: str,
        attribute_documentation: str | None,
        expected_docargs: list[Arg],
        expected_codeargs: list[Arg],
        expected_violations: list[int],
) -> None:
    final_src = src.format(
        attribute_documentation=attribute_documentation or ''
    )
    parsed = ast.parse(final_src)
    node = parsed.body[0]
    assert isinstance(node, ast.ClassDef)

    violations: list[Violation] = []
    docArgs, codeArgs = getDocumentedAndCodeClassArgLists(
        node=node,
        style=style,
        ignorePrivateClassAttributes=True,
        ignoreUnderscoreOnlyClassAttributes=True,
        ignoreSpecialDunderClassAttributes=True,
        treatPropertyMethodsAsClassAttributes=False,
        onlyAttrsWithClassVarAreTreatedAsClassAttrs=False,
        checkArgDefaults=False,
        violations=violations,
        skipCheckingShortDocstrings=False,
        requireInlineClassVarDocs=True,
        argTypeHintsInDocstring=True,
    ) or (None, None)

    assert [v.code for v in violations] == expected_violations
    assert docArgs == ArgList(expected_docargs)
    assert codeArgs == ArgList(expected_codeargs)


expected_doc_src3_no_inline = [Arg(name='field2', typeHint='str')]
expected_code_src3_no_inline = [
    Arg(name='field1', typeHint='int'),
    Arg(name='field2', typeHint='str'),
]


@pytest.mark.parametrize(
    (
        'src',
        'style',
        'attribute_documentation',
        'expected_docargs',
        'expected_codeargs',
        'expected_violations',
    ),
    [
        (
            src3,
            'sphinx',
            sphinx_attr_doc,
            expected_doc_src3_no_inline,
            expected_code_src3_no_inline,
            # Expect DOC606 because inline docstrings are not accepted here
            [606],
        ),
        (
            src3,
            'google',
            google_attr_doc,
            expected_doc_src3_no_inline,
            expected_code_src3_no_inline,
            # Expect DOC606 because inline docstrings are not accepted here
            [606],
        ),
        (
            src3,
            'numpy',
            numpy_attr_doc,
            expected_doc_src3_no_inline,
            expected_code_src3_no_inline,
            # Expect DOC606 because inline docstrings are not accepted here
            [606],
        ),
    ],
)
def testGetDocumentedAndCodeClassArgListsWithoutInlineClassVarDocs(
        src: str,
        style: str,
        attribute_documentation: str | None,
        expected_docargs: list[Arg],
        expected_codeargs: list[Arg],
        expected_violations: list[int],
) -> None:
    final_src = src.format(
        attribute_documentation=attribute_documentation or ''
    )
    parsed = ast.parse(final_src)
    node = parsed.body[0]
    assert isinstance(node, ast.ClassDef)

    violations: list[Violation] = []
    docArgs, codeArgs = getDocumentedAndCodeClassArgLists(
        node=node,
        style=style,
        ignorePrivateClassAttributes=True,
        ignoreUnderscoreOnlyClassAttributes=True,
        ignoreSpecialDunderClassAttributes=True,
        treatPropertyMethodsAsClassAttributes=False,
        onlyAttrsWithClassVarAreTreatedAsClassAttrs=False,
        checkArgDefaults=False,
        violations=violations,
        skipCheckingShortDocstrings=False,
        requireInlineClassVarDocs=False,
        argTypeHintsInDocstring=True,
    ) or (None, None)

    assert [v.code for v in violations] == expected_violations
    assert docArgs == ArgList(expected_docargs)
    assert codeArgs == ArgList(expected_codeargs)


@pytest.mark.parametrize(
    (
        'src',
        'initial_docArgs',
        'requireInlineClassVarDocs',
        'argTypeHintsInDocstring',
        'expected_docargs',
        'expected_violations',
    ),
    [
        # src1: Simple inline doc without type hints
        (
            src1,
            ArgList([]),
            True,
            True,
            [Arg(name='field1', typeHint='')],
            [],
        ),
        (
            src1,
            ArgList([]),
            True,
            False,
            [Arg(name='field1', typeHint='')],
            [],
        ),
        (
            src1,
            ArgList([]),
            False,
            True,
            [],
            [606],
        ),
        # src2: Multiple inline docs with type hints
        (
            src2,
            ArgList([]),
            True,
            True,
            [
                Arg(name='field1', typeHint='int'),
                Arg(name='field2', typeHint='str'),
                Arg(name='field3', typeHint='int'),
            ],
            [],
        ),
        (
            src2,
            ArgList([]),
            True,
            False,
            [
                Arg(name='field1', typeHint=''),
                Arg(name='field2', typeHint=''),
                Arg(name='field3', typeHint=''),
            ],
            [],
        ),
        (
            src2,
            ArgList([]),
            False,
            True,
            [],
            [606, 606, 606],
        ),
        # src4: Partial inline docs (field1 has no doc, field2 has doc)
        (
            src4,
            ArgList([]),
            True,
            True,
            [Arg(name='field2', typeHint='')],
            [],
        ),
        (
            src4,
            ArgList([]),
            False,
            True,
            [],
            [606],
        ),
        # src5: Type mismatch between annotation and inline doc
        (
            src5,
            ArgList([]),
            True,
            True,
            [Arg(name='field1', typeHint='str')],
            [],
        ),
        (
            src5,
            ArgList([]),
            True,
            False,
            [Arg(name='field1', typeHint='')],
            [],
        ),
    ],
)
def testUpdateDocumentedArgListWithInlineDocstrings(
        src: str,
        initial_docArgs: ArgList,
        requireInlineClassVarDocs: bool,
        argTypeHintsInDocstring: bool,
        expected_docargs: list[Arg],
        expected_violations: list[int],
) -> None:
    parsed = ast.parse(src)
    node = parsed.body[0]
    assert isinstance(node, ast.ClassDef)

    # Extract the class attributes from the code
    codeArgs = extractClassAttributesFromNode(
        node=node,
        ignorePrivateClassAttributes=True,
        ignoreUnderscoreOnlyClassAttributes=True,
        ignoreSpecialDunderClassAttributes=True,
        treatPropertyMethodsAsClassAttrs=False,
        onlyAttrsWithClassVarAreTreatedAsClassAttrs=False,
        checkArgDefaults=False,
    )

    # Start with initial docArgs
    docArgs = ArgList(list(initial_docArgs.infoList))
    violations: list[Violation] = []

    # Call the function to test
    updateDocumentedArgListWithInlineDocstrings(
        node=node,
        docArgs=docArgs,
        codeArgs=codeArgs,
        argTypeHintsInDocstring=argTypeHintsInDocstring,
        requireInlineClassVarDocs=requireInlineClassVarDocs,
        violations=violations,
    )

    # Verify results
    assert [v.code for v in violations] == expected_violations
    assert docArgs == ArgList(expected_docargs)


@pytest.mark.parametrize(
    (
        'ignorePrivateClassAttributes',
        'ignoreUnderscoreOnlyClassAttributes',
        'ignoreSpecialDunderClassAttributes',
        'expectedNames',
    ),
    [
        (True, True, True, ['public']),
        (True, True, False, ['public', '__slots__']),
        (True, False, True, ['public', '_']),
        (True, False, False, ['public', '_', '__slots__']),
        (False, True, True, ['public', '_private']),
        (False, True, False, ['public', '_private', '__slots__']),
        (False, False, True, ['public', '_private', '_']),
        (False, False, False, ['public', '_private', '_', '__slots__']),
    ],
)
def testInlineClassAttributeDocsRespectNameKinds(
        ignorePrivateClassAttributes: bool,
        ignoreUnderscoreOnlyClassAttributes: bool,
        ignoreSpecialDunderClassAttributes: bool,
        expectedNames: list[str],
) -> None:
    """Ensure inline docs use the prefiltered class-attribute names."""
    parsed = ast.parse(
        dedent(
            '''
            class Example:
                """Class with inline attribute documentation."""

                public: int
                """int: A public attribute."""

                _private: str
                """str: A private attribute."""

                _: bool
                """bool: An underscore-only attribute."""

                __slots__: tuple[str, ...]
                """tuple[str, ...]: Special protocol metadata."""
            '''
        )
    )
    node = parsed.body[0]
    assert isinstance(node, ast.ClassDef)
    codeArgs = extractClassAttributesFromNode(
        node=node,
        ignorePrivateClassAttributes=ignorePrivateClassAttributes,
        ignoreUnderscoreOnlyClassAttributes=(
            ignoreUnderscoreOnlyClassAttributes
        ),
        ignoreSpecialDunderClassAttributes=ignoreSpecialDunderClassAttributes,
        treatPropertyMethodsAsClassAttrs=False,
        onlyAttrsWithClassVarAreTreatedAsClassAttrs=False,
        checkArgDefaults=False,
    )
    docArgs = ArgList([])
    violations: list[Violation] = []

    updateDocumentedArgListWithInlineDocstrings(
        node=node,
        docArgs=docArgs,
        codeArgs=codeArgs,
        argTypeHintsInDocstring=True,
        requireInlineClassVarDocs=True,
        violations=violations,
    )

    assert [arg.name for arg in codeArgs.infoList] == expectedNames
    assert [arg.name for arg in docArgs.infoList] == expectedNames
    assert violations == []


@pytest.mark.parametrize('skipCheckingPrivateFunctions', [True, False])
@pytest.mark.parametrize(
    ('functionName', 'skippedWhenEnabled'),
    [
        ('value', False),
        ('_private', True),
        ('__name_mangled', True),
        ('_', True),
        ('__', True),
        ('___', True),
        ('__special__', False),
        ('__init__', False),
    ],
)
def testShouldSkipCheckingPrivateFunction(
        functionName: str,
        skippedWhenEnabled: bool,
        skipCheckingPrivateFunctions: bool,
) -> None:
    """Ensure private and underscore-only functions are the ones skipped."""
    assert shouldSkipCheckingPrivateFunction(
        name=functionName,
        skipCheckingPrivateFunctions=skipCheckingPrivateFunctions,
    ) is (skipCheckingPrivateFunctions and skippedWhenEnabled)


@pytest.mark.parametrize('ignoreSpecialDunderArgs', [True, False])
@pytest.mark.parametrize('ignoreUnderscoreOnlyArgs', [True, False])
@pytest.mark.parametrize('ignorePrivateArgs', [True, False])
@pytest.mark.parametrize(
    ('name', 'controllingOption'),
    [
        ('value', None),
        ('_private', 'ignorePrivateArgs'),
        ('_', 'ignoreUnderscoreOnlyArgs'),
        ('__', 'ignoreUnderscoreOnlyArgs'),
        ('__special__', 'ignoreSpecialDunderArgs'),
        ('*_', 'ignoreUnderscoreOnlyArgs'),
        ('**__', 'ignoreUnderscoreOnlyArgs'),
        ('*_private', 'ignorePrivateArgs'),
        ('**__private', 'ignorePrivateArgs'),
        ('**__special__', 'ignoreSpecialDunderArgs'),
    ],
)
def testShouldIgnoreArgumentName(
        name: str,
        controllingOption: str | None,
        ignorePrivateArgs: bool,
        ignoreUnderscoreOnlyArgs: bool,
        ignoreSpecialDunderArgs: bool,
) -> None:
    """
    Check which argument names ``shouldIgnoreArgumentName()`` ignores.

    Each non-public name is controlled by exactly one option: private names
    (such as ``_private``) by ``ignorePrivateArgs``, underscore-only names
    (such as ``_``) by ``ignoreUnderscoreOnlyArgs``, and special dunder names
    (such as ``__special__``) by ``ignoreSpecialDunderArgs``. Public names are
    never ignored. A leading ``*`` or ``**`` doesn't change the result, so
    ``*_private`` is treated like ``_private``.
    """
    options = {
        'ignorePrivateArgs': ignorePrivateArgs,
        'ignoreUnderscoreOnlyArgs': ignoreUnderscoreOnlyArgs,
        'ignoreSpecialDunderArgs': ignoreSpecialDunderArgs,
    }
    expected = controllingOption is not None and options[controllingOption]
    assert shouldIgnoreArgumentName(name=name, **options) is expected


@pytest.mark.parametrize(
    ('qualifiedName', 'expected'),
    [
        (
            'typing.Iterator',
            '(Note: pydoclint only recognizes the bare name `Iterator`, not'
            ' `typing.Iterator`. If this is the `Iterator` from `typing` or'
            ' `collections.abc`, please import it using "from collections.abc'
            ' import Iterator" and write `Iterator` instead.)',
        ),
        (
            'collections.abc.Generator',
            '(Note: pydoclint only recognizes the bare name `Generator`, not'
            ' `collections.abc.Generator`. If this is the `Generator` from'
            ' `typing` or `collections.abc`, please import it using "from'
            ' collections.abc import Generator" and write `Generator`'
            ' instead.)',
        ),
        (
            't.AsyncIterable',
            '(Note: pydoclint only recognizes the bare name `AsyncIterable`,'
            ' not `t.AsyncIterable`. If this is the `AsyncIterable` from'
            ' `typing` or `collections.abc`, please import it using "from'
            ' collections.abc import AsyncIterable" and write `AsyncIterable`'
            ' instead.)',
        ),
    ],
)
def testGenerateBareNameNote(qualifiedName: str, expected: str) -> None:
    """
    Test the full text of the note that tells the user to replace a qualified
    name (such as ``typing.Iterator``) with the bare name (``Iterator``).
    """
    assert generateBareNameNote(qualifiedName) == expected


@pytest.mark.parametrize(
    (
        'qualifiedName',
        'body',
        'hasYieldsSection',
        'hasPlaceholderBody',
        'expected',
    ),
    [
        # The function yields
        ('typing.Iterator', 'yield 1', True, False, True),
        ('typing.Iterator', 'yield 1', False, False, True),
        ('typing.Iterator', 'yield 1\n    return', True, False, True),
        ('typing.Iterator', 'yield from [1, 2]', True, False, True),
        # A function that yields and returns a value needs a generator
        ('typing.Generator', 'yield 1\n    return 2', True, False, True),
        (
            'collections.abc.Generator',
            'yield 1\n    return 2',
            True,
            False,
            True,
        ),
        ('typing.Generator', 'yield 1\n    return None', True, False, True),
        ('typing.Iterator', 'yield 1\n    return None', True, False, False),
        ('typing.AsyncGenerator', 'yield 1\n    return 2', True, False, False),
        ('typing.Iterator', 'yield 1\n    return 2', True, False, False),
        (
            'typing.Iterator',
            'if x:\n        return\n\n    yield 1\n    return 2',
            True,
            False,
            False,
        ),
        # A placeholder body: the "Yields" section shows that it yields
        ('typing.Iterator', '...', True, True, True),
        ('typing.Iterator', '...', False, True, False),
        ('typing.Iterator', 'return iter([1])', True, True, False),
        ('typing.Iterator', 'return', True, True, False),
        # A placeholder body can still have "yield" statements
        ('typing.Iterator', 'yield 1', False, True, True),
        # A real body that doesn't yield
        ('typing.Iterator', '...', True, False, False),
        ('typing.Iterator', 'return iter([1])', True, False, False),
        ('np.random.Generator', 'return rng', False, False, False),
        # What a nested function yields or returns doesn't count
        (
            'typing.Generator',
            'def inner():\n        yield 1\n\n    return inner()',
            False,
            False,
            False,
        ),
        (
            'typing.Iterator',
            'def double(x):\n        return 2 * x\n\n    yield double(1)',
            True,
            False,
            True,
        ),
    ],
)
def testShouldUseBareName(
        qualifiedName: str,
        body: str,
        hasYieldsSection: bool,
        hasPlaceholderBody: bool,
        expected: bool,
) -> None:
    """
    Test when the user should be told to replace a qualified name (such as
    ``typing.Iterator``) with the bare name (``Iterator``).

    That is only useful if the function yields, and if the bare name is a
    correct annotation for it:

    - A function with "yield" statements yields. If it also returns a value
      (including ``None``), it needs ``Generator``, so no other name is
      correct. A "return" without a value doesn't matter.
    - Stub files and abstract methods (``hasPlaceholderBody``) usually have no
      "yield" statements to look for. There, a "Yields" section
      (``hasYieldsSection``) shows that the function yields, unless its body
      has a "return" statement.
    - Any other function without "yield" statements doesn't yield, even if it
      has a "Yields" section.
    """
    node = ast.parse(f'def func() -> {qualifiedName}:\n    {body}').body[0]
    assert isinstance(node, ast.FunctionDef)
    result = shouldUseBareName(
        node,
        qualifiedName=qualifiedName,
        hasYieldsSection=hasYieldsSection,
        hasPlaceholderBody=hasPlaceholderBody,
    )
    assert result is expected


@pytest.mark.parametrize(
    ('qualifiedName', 'expected'),
    [
        ('typing.Iterator', 'Iterator'),
        ('collections.abc.Generator', 'Generator'),
        ('Iterator', 'Iterator'),
    ],
)
def testGetBareName(qualifiedName: str, expected: str) -> None:
    """
    Test that getBareName() gives the part after the last dot, or the whole
    name if there is no dot.
    """
    assert getBareName(qualifiedName) == expected


@pytest.mark.parametrize(
    ('codes', 'remainingCodes', 'expected'),
    [
        ([], [], []),
        # All the violations go away
        (
            [201, 402],
            [],
            [
                'DOC201: does not have a return section in docstring (A note.)',
                'DOC402: has "yield" statements, but the docstring does not'
                ' have a "Yields" section (A note.)',
            ],
        ),
        # One of them goes away
        (
            [201, 402],
            [402],
            [
                'DOC201: does not have a return section in docstring (A note.)',
                'DOC402: has "yield" statements, but the docstring does not'
                ' have a "Yields" section',
            ],
        ),
        # None of them goes away
        (
            [201],
            [201],
            ['DOC201: does not have a return section in docstring'],
        ),
        # The same code is there twice, and one of the two goes away
        (
            [201, 201],
            [201],
            [
                'DOC201: does not have a return section in docstring',
                'DOC201: does not have a return section in docstring (A note.)',
            ],
        ),
        # The same code is there twice, and neither goes away
        (
            [201, 201],
            [201, 201],
            [
                'DOC201: does not have a return section in docstring',
                'DOC201: does not have a return section in docstring',
            ],
        ),
        # Another violation appears instead
        (
            [201],
            [402],
            ['DOC201: does not have a return section in docstring (A note.)'],
        ),
    ],
)
def testAddNoteToViolations(
        codes: list[int],
        remainingCodes: list[int],
        expected: list[str],
) -> None:
    """
    Test that addNoteToViolations() adds the note to the violations that go
    away, that is, those that are not among the remaining violations.

    The violations are matched one by one, and only by their codes: the
    remaining violations here have a different message, which doesn't matter.
    """
    newViolations = addNoteToViolations(
        [Violation(code=code, line=1) for code in codes],
        note='(A note.)',
        remainingViolations=[
            Violation(code=code, line=1, msgPostfix='Different.')
            for code in remainingCodes
        ],
    )
    assert list(map(str, newViolations)) == expected


def testAddNoteToViolationsKeepsOriginals() -> None:
    """
    Test that addNoteToViolations() gives a new list, and doesn't change the
    list and the violations that were passed in.
    """
    violations = [Violation(code=201, line=1)]
    newViolations = addNoteToViolations(
        violations, note='(A note.)', remainingViolations=[]
    )
    assert list(map(str, newViolations)) == [
        'DOC201: does not have a return section in docstring (A note.)'
    ]
    assert list(map(str, violations)) == [
        'DOC201: does not have a return section in docstring'
    ]
