# See https://github.com/jsh9/pydoclint/issues/343
from collections.abc import AsyncGenerator, Generator, Iterator
from typing import Annotated, Literal


def returnAnnotatedHash() -> Annotated[int, "#x"]:
    """
    Return an Annotated int whose metadata contains ``#``.

    Returns
    -------
    Annotated[int, "#x"]
        A value.
    """
    return 1


def returnLiteralBracket() -> Literal['a]', 'b']:
    """
    Return a Literal string containing ``]``.

    Returns
    -------
    Literal['a]', 'b']
        A token.
    """
    return 'a]'


def returnDecomposedTupleWithQuotedChars() -> tuple[
    Annotated[int, '#x'],
    Literal['a]', 'b'],
]:
    """
    Return a decomposed tuple whose elements contain ``#`` and ``]`` in strings.

    Returns
    -------
    Annotated[int, '#x']
        First element.
    Literal['a]', 'b']
        Second element.
    """
    return 1, 'a]'


def returnMismatchedAnnotatedHash() -> Annotated[int, '#x']:
    """
    Return an Annotated int documented with the wrong return type.

    Returns
    -------
    str
        Wrong type.
    """
    return 1


def returnMismatchedLiteralBracket() -> Literal['a]', 'b']:
    """
    Return a Literal string documented with the wrong return type.

    Returns
    -------
    str
        Wrong type.
    """
    return 'a]'


def returnWholeTupleWithQuotedChars() -> tuple[
    Annotated[int, '#x'],
    Literal['a]', 'b'],
]:
    """
    Return a tuple that is documented as a whole.

    Returns
    -------
    tuple[Annotated[int, '#x'], Literal['a]', 'b']]
        Both elements.
    """
    return 1, 'a]'


def returnDecomposedTupleWithWrongCount() -> tuple[
    Annotated[int, '#x'],
    Literal['a]', 'b'],
]:
    """
    Return a decomposed tuple, with one element missing in the docstring.

    Returns
    -------
    Annotated[int, '#x']
        First element.
    """
    return 1, 'a]'


def returnDecomposedTupleWithWrongType() -> tuple[
    Annotated[int, '#x'],
    Literal['a]', 'b'],
]:
    """
    Return a decomposed tuple, with the second element's type wrong.

    Returns
    -------
    Annotated[int, '#x']
        First element.
    str
        Wrong type.
    """
    return 1, 'a]'


def returnDecomposedTupleWithQuotedCharsLast() -> tuple[
    str,
    Annotated[int, '#x'],
]:
    """
    Return a decomposed tuple whose last element contains ``#`` in a string.

    Returns
    -------
    str
        First element.
    Annotated[int, '#x']
        Second element.
    """
    return 'a', 1


def returnSingleElementTuple() -> tuple[Annotated[int, '#x']]:
    """
    Return a decomposed tuple that has only one element.

    Returns
    -------
    Annotated[int, '#x']
        The only element.
    """
    return (1,)


def returnSingleElementTupleWithWrongType() -> tuple[Literal['a]', 'b']]:
    """
    Return a decomposed one-element tuple documented with the wrong type.

    Returns
    -------
    str
        Wrong type.
    """
    return ('a]',)


def returnVariadicTuple() -> tuple[Annotated[int, '#x'], ...]:
    """
    Return a tuple of unknown length, which can't be decomposed.

    Returns
    -------
    tuple[Annotated[int, '#x'], ...]
        All elements.
    """
    return 1, 2


def returnVariadicTupleDecomposed() -> tuple[Annotated[int, '#x'], ...]:
    """
    Return a tuple of unknown length, documented as its element type.

    Returns
    -------
    Annotated[int, '#x']
        Wrong: this isn't the whole tuple.
    """
    return 1, 2


def returnForwardReferenceTuple() -> "tuple[Annotated[int, '#x'], str]":
    """
    Return a decomposed tuple whose whole annotation is a forward reference.

    Returns
    -------
    Annotated[int, '#x']
        First element.
    str
        Second element.
    """
    return 1, 'a'


def returnTupleOfForwardReferences() -> tuple["Annotated[int, '#x']", 'str']:
    """
    Return a decomposed tuple whose elements are forward references.

    Returns
    -------
    Annotated[int, '#x']
        First element.
    str
        Second element.
    """
    return 1, 'a'


def returnOptionalTuple() -> tuple[Annotated[int, '#x'], str] | None:
    """
    Return a tuple or None, which can't be decomposed.

    Returns
    -------
    tuple[Annotated[int, '#x'], str] | None
        Both elements, or None.
    """
    return None


class MyClass:
    """A class with methods."""

    def returnAnnotatedHash(self) -> Annotated[int, '#x']:
        """
        Return an Annotated int whose metadata contains ``#``.

        Returns
        -------
        Annotated[int, '#x']
            A value.
        """
        return 1

    async def returnDecomposedTuple(self) -> tuple[
        Annotated[int, '#x'],
        Literal['a]', 'b'],
    ]:
        """
        Return a decomposed tuple, with the first element's type wrong.

        Returns
        -------
        str
            Wrong type.
        Literal['a]', 'b']
            Second element.
        """
        return 1, 'a]'


def yieldAnnotatedHash() -> Iterator[Annotated[int, '#x']]:
    """
    Yield an Annotated int, documented without quotes.

    Yields
    ------
    Annotated[int, #x]
        A value.
    """
    yield 1


def yieldAnnotatedHashWithQuotes() -> Iterator[Annotated[int, '#x']]:
    """
    Yield an Annotated int, documented with quotes.

    This is DOC404 because yield types are compared as text, and the yield type
    from the signature has no quotes.

    Yields
    ------
    Annotated[int, '#x']
        A value.
    """
    yield 1


def yieldWithoutYieldsSection(arg1: int) -> Iterator[Annotated[int, '#x']]:
    """
    Yield an Annotated int, without a "Yields" section in the docstring.

    Parameters
    ----------
    arg1 : int
        An argument.
    """
    yield arg1


async def asyncYieldWithoutYieldsSection(arg1: int) -> AsyncGenerator[
    Literal['a]', 'b'],
    None,
]:
    """
    Yield a Literal string, without a "Yields" section in the docstring.

    Parameters
    ----------
    arg1 : int
        An argument.
    """
    yield 'a]'


def yieldNothingWithoutYieldsSection(arg1: int) -> Generator[
    None,
    Annotated[int, '#x'],
    None,
]:
    """
    Yield None, which doesn't need a "Yields" section in the docstring.

    Parameters
    ----------
    arg1 : int
        An argument.
    """
    print(arg1)
    yield


def yieldMismatchedAnnotatedHash() -> Iterator[Annotated[int, '#x']]:
    """
    Yield an Annotated int documented with the wrong yield type.

    Yields
    ------
    str
        A value.
    """
    yield 1


def yieldLiteralBracket() -> Generator[Literal['a]', 'b'], None, None]:
    """
    Yield a Literal string containing ``]``.

    Yields
    ------
    Literal['a], b]
        A value.
    """
    yield 'a]'


def yieldMismatchedLiteralBracket() -> Generator[Literal['a]', 'b']]:
    """
    Yield a Literal string documented with the wrong yield type.

    Yields
    ------
    str
        A value.
    """
    yield 'a]'


async def asyncYieldAnnotatedHash() -> AsyncGenerator[
    Annotated[int, '#x'],
    None,
]:
    """
    Yield an Annotated int from an async generator.

    Yields
    ------
    Annotated[int, #x]
        A value.
    """
    yield 1


async def asyncYieldMismatchedLiteralBracket() -> AsyncGenerator[
    Literal['a]', 'b'],
]:
    """
    Yield a Literal string documented with the wrong yield type.

    Yields
    ------
    int
        A value.
    """
    yield 'a]'


def yieldAndReturnAnnotatedHash() -> Generator[
    int,
    None,
    Annotated[int, '#x'],
]:
    """
    Yield an int, and return an Annotated int.

    Yields
    ------
    int
        A value.

    Returns
    -------
    Annotated[int, '#x']
        A value.
    """
    yield 1
    return 1


def yieldAndReturnLiteralBracket() -> Generator[
    Annotated[int, '#x'],
    None,
    Literal['a]', 'b'],
]:
    """
    Yield an Annotated int, and return a Literal string.

    Yields
    ------
    Annotated[int, #x]
        A value.

    Returns
    -------
    Literal['a]', 'b']
        A value.
    """
    yield 1
    return 'a]'


def yieldAndReturnMismatchedLiteralBracket() -> Generator[
    int,
    None,
    Literal['a]', 'b'],
]:
    """
    Yield an int, and return a Literal string documented with the wrong type.

    Yields
    ------
    int
        A value.

    Returns
    -------
    str
        A value.
    """
    yield 1
    return 'a]'


def yieldAndReturnWholeTuple() -> Generator[
    int,
    None,
    tuple[Annotated[int, '#x'], str],
]:
    """
    Yield an int, and return a tuple that is documented as a whole.

    Yields
    ------
    int
        A value.

    Returns
    -------
    tuple[Annotated[int, '#x'], str]
        A value.
    """
    yield 1
    return 1, 'a'


def yieldAndReturnDecomposedTuple() -> Generator[
    int,
    None,
    tuple[Annotated[int, '#x'], Literal['a]', 'b']],
]:
    """
    Yield an int, and return a decomposed tuple.

    Yields
    ------
    int
        A value.

    Returns
    -------
    Annotated[int, '#x']
        Element 1.
    Literal['a]', 'b']
        Element 2.
    """
    yield 1
    return 1, 'a]'


def yieldAndReturnDecomposedTupleWithWrongType() -> Generator[
    int,
    None,
    tuple[Annotated[int, '#x'], Literal['a]', 'b']],
]:
    """
    Yield an int, and return a decomposed tuple with a wrong type.

    Yields
    ------
    int
        A value.

    Returns
    -------
    Annotated[int, '#x']
        Element 1.
    str
        Element 2.
    """
    yield 1
    return 1, 'a]'


def yieldAndReturnDecomposedTupleWithWrongCount() -> Generator[
    int,
    None,
    tuple[Annotated[int, '#x'], Literal['a]', 'b']],
]:
    """
    Yield an int, and return a decomposed tuple with an element missing.

    Yields
    ------
    int
        A value.

    Returns
    -------
    Annotated[int, '#x']
        A value.
    """
    yield 1
    return 1, 'a]'


def returnTupleOfOddlyFormattedForwardReferences() -> tuple[
    'dict[str,int]',
    'int|None',
]:
    """
    Return a decomposed tuple whose elements are forward references that
    aren't formatted like the docstring.

    Returns
    -------
    dict[str, int]
        Element 1.
    int | None
        Element 2.
    """
    return {}, None


# The functions below have no violations. Each of them has another kind of
# string in its return annotation.


def returnOpeningBracket() -> Annotated[int, '[']:
    """
    Return a value. Its type has an opening bracket in a string.

    Returns
    -------
    Annotated[int, '[']
        A value.
    """
    return 1


def returnParenthesis() -> Annotated[int, ')']:
    """
    Return a value. Its type has a closing parenthesis in a string.

    Returns
    -------
    Annotated[int, ')']
        A value.
    """
    return 1


def returnHashInTheMiddle() -> Annotated[int, 'a # b']:
    """
    Return a value. Its type has a hash between words in a string.

    Returns
    -------
    Annotated[int, 'a # b']
        A value.
    """
    return 1


def returnHashNextToBracket() -> Literal['#]', ']#']:
    """
    Return a value. Its type has a hash next to a bracket in a string.

    Returns
    -------
    Literal['#]', ']#']
        A value.
    """
    return 1


def returnQuoteAndBracket() -> Literal["it's]"]:
    """
    Return a value. Its type has a quote and a bracket in a string.

    Returns
    -------
    Literal["it's]"]
        A value.
    """
    return 1


def returnBackslash() -> Annotated[int, '\\']:
    r"""
    Return a value. Its type has a backslash in a string.

    Returns
    -------
    Annotated[int, '\\']
        A value.
    """
    return 1


def returnNonAscii() -> Annotated[int, 'é 🎉']:
    """
    Return a value. Its type has non-ASCII characters in a string.

    Returns
    -------
    Annotated[int, 'é 🎉']
        A value.
    """
    return 1


def returnStringInCall() -> Annotated[int, dict(title='a]')]:
    """
    Return a value. Its type has a bracket in a string in a call.

    Returns
    -------
    Annotated[int, dict(title='a]')]
        A value.
    """
    return 1


def yieldClosingBracket() -> Iterator[Annotated[int, ']']]:
    """
    Yield a value. Its type has a closing bracket in a string.

    Yields
    ------
    Annotated[int, ]]
        A value.
    """
    yield 1


def yieldBrace() -> Iterator[Annotated[int, '{']]:
    """
    Yield a value. Its type has an opening brace in a string.

    Yields
    ------
    Annotated[int, {]
        A value.
    """
    yield 1


def yieldDoubleQuotes() -> Iterator[Annotated[int, 'say "hi"']]:
    """
    Yield a value. Its type has double quotes in a string.

    Yields
    ------
    Annotated[int, say hi]
        A value.
    """
    yield 1


def yieldSeveralWords() -> Iterator[Annotated[int, 'at least one']]:
    """
    Yield a value. Its type has several words in a string.

    Yields
    ------
    Annotated[int, at least one]
        A value.
    """
    yield 1


def yieldKeyword() -> Iterator[Annotated[int, 'return']]:
    """
    Yield a value. Its type has a Python keyword in a string.

    Yields
    ------
    Annotated[int, return]
        A value.
    """
    yield 1


def yieldBytes() -> Iterator[Annotated[int, b'#]']]:
    """
    Yield a value. Its type has a hash and a bracket in a bytes literal.

    Yields
    ------
    Annotated[int, b#]]
        A value.
    """
    yield 1


def yieldAndReturnLineBreak() -> Generator[int, None, Annotated[int, 'a\nb']]:
    r"""
    Yield and return a value. Its type has a line break in a string.

    Yields
    ------
    int
        A value.

    Returns
    -------
    Annotated[int, 'a\nb']
        A value.
    """
    yield 1
    return 1


def yieldAndReturnEmptyString() -> Generator[int, None, Literal['', ']']]:
    """
    Yield and return a value. Its type has an empty string.

    Yields
    ------
    int
        A value.

    Returns
    -------
    Literal['', ']']
        A value.
    """
    yield 1
    return 1


def yieldAndReturnTripleQuotes() -> Generator[
    int,
    None,
    Annotated[int, "'''#"],
]:
    """
    Yield and return a value. Its type has three quotes and a hash in a string.

    Yields
    ------
    int
        A value.

    Returns
    -------
    Annotated[int, "'''#"]
        A value.
    """
    yield 1
    return 1


def yieldAndReturnJoinedStrings() -> Generator[
    int,
    None,
    Annotated[int, 'a' '#b'],
]:
    """
    Yield and return a value. Its type has a hash in two joined strings.

    Yields
    ------
    int
        A value.

    Returns
    -------
    Annotated[int, 'a' '#b']
        A value.
    """
    yield 1
    return 1


def yieldAndReturnUnfinishedType() -> Generator[
    int,
    None,
    Annotated[int, 'tuple[int'],
]:
    """
    Yield and return a value. Its type has an unfinished type in a string.

    Yields
    ------
    int
        A value.

    Returns
    -------
    Annotated[int, 'tuple[int']
        A value.
    """
    yield 1
    return 1


def yieldAndReturnDefaultValue() -> Generator[
    int,
    None,
    Annotated[int, '#, default=3'],
]:
    """
    Yield and return a value. Its type has a default value in a string.

    Yields
    ------
    int
        A value.

    Returns
    -------
    Annotated[int, '#, default=3']
        A value.
    """
    yield 1
    return 1
