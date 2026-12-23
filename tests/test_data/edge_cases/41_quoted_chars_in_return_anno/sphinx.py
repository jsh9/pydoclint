# See https://github.com/jsh9/pydoclint/issues/343
from collections.abc import AsyncGenerator, Generator, Iterator
from typing import Annotated, Literal


def returnAnnotatedHash() -> Annotated[int, "#x"]:
    """
    Return an Annotated int whose metadata contains ``#``.

    :return: A value.
    :rtype: Annotated[int, "#x"]
    """
    return 1


def returnLiteralBracket() -> Literal['a]', 'b']:
    """
    Return a Literal string containing ``]``.

    :return: A token.
    :rtype: Literal['a]', 'b']
    """
    return 'a]'


def returnMismatchedAnnotatedHash() -> Annotated[int, '#x']:
    """
    Return an Annotated int documented with the wrong return type.

    :return: Wrong type.
    :rtype: str
    """
    return 1


def returnMismatchedLiteralBracket() -> Literal['a]', 'b']:
    """
    Return a Literal string documented with the wrong return type.

    :return: Wrong type.
    :rtype: str
    """
    return 'a]'


def returnTupleWithQuotedChars() -> tuple[
    Annotated[int, '#x'],
    Literal['a]', 'b'],
]:
    """
    Return a tuple whose elements contain ``#`` and ``]`` in strings.

    :return: Both elements.
    :rtype: tuple[Annotated[int, '#x'], Literal['a]', 'b']]
    """
    return 1, 'a]'


def returnMismatchedTupleWithQuotedChars() -> tuple[
    Literal['a]', 'b'],
    Annotated[int, '#x'],
]:
    """
    Return a tuple documented with the wrong return type.

    :return: Wrong type.
    :rtype: str
    """
    return 'a]', 1


def returnForwardReferenceTuple() -> "tuple[Annotated[int, '#x'], str]":
    """
    Return a tuple whose whole annotation is a forward reference.

    :return: Both elements.
    :rtype: tuple[Annotated[int, '#x'], str]
    """
    return 1, 'a'


class MyClass:
    """A class with methods."""

    def returnAnnotatedHash(self) -> Annotated[int, '#x']:
        """
        Return an Annotated int whose metadata contains ``#``.

        :return: A value.
        :rtype: Annotated[int, '#x']
        """
        return 1

    async def returnLiteralBracket(self) -> Literal['a]', 'b']:
        """
        Return a Literal string documented with the wrong return type.

        :return: Wrong type.
        :rtype: int
        """
        return 'a]'


def yieldAnnotatedHash() -> Iterator[Annotated[int, '#x']]:
    """
    Yield an Annotated int, documented without quotes.

    :yield: A value.
    :ytype: Annotated[int, #x]
    """
    yield 1


def yieldAnnotatedHashWithQuotes() -> Iterator[Annotated[int, '#x']]:
    """
    Yield an Annotated int, documented with quotes.

    This is DOC404 because yield types are compared as text, and the yield type
    from the signature has no quotes.

    :yield: A value.
    :ytype: Annotated[int, '#x']
    """
    yield 1


def yieldWithoutYieldsSection(arg1: int) -> Iterator[Annotated[int, '#x']]:
    """
    Yield an Annotated int, without a "Yields" section in the docstring.

    :param arg1: An argument.
    :type arg1: int
    """
    yield arg1


async def asyncYieldWithoutYieldsSection(arg1: int) -> AsyncGenerator[
    Literal['a]', 'b'],
    None,
]:
    """
    Yield a Literal string, without a "Yields" section in the docstring.

    :param arg1: An argument.
    :type arg1: int
    """
    yield 'a]'


def yieldNothingWithoutYieldsSection(arg1: int) -> Generator[
    None,
    Annotated[int, '#x'],
    None,
]:
    """
    Yield None, which doesn't need a "Yields" section in the docstring.

    :param arg1: An argument.
    :type arg1: int
    """
    print(arg1)
    yield


def yieldMismatchedAnnotatedHash() -> Iterator[Annotated[int, '#x']]:
    """
    Yield an Annotated int documented with the wrong yield type.

    :yield: A value.
    :ytype: str
    """
    yield 1


def yieldLiteralBracket() -> Generator[Literal['a]', 'b'], None, None]:
    """
    Yield a Literal string containing ``]``.

    :yield: A value.
    :ytype: Literal['a], b]
    """
    yield 'a]'


def yieldMismatchedLiteralBracket() -> Generator[Literal['a]', 'b']]:
    """
    Yield a Literal string documented with the wrong yield type.

    :yield: A value.
    :ytype: str
    """
    yield 'a]'


async def asyncYieldAnnotatedHash() -> AsyncGenerator[
    Annotated[int, '#x'],
    None,
]:
    """
    Yield an Annotated int from an async generator.

    :yield: A value.
    :ytype: Annotated[int, #x]
    """
    yield 1


async def asyncYieldMismatchedLiteralBracket() -> AsyncGenerator[
    Literal['a]', 'b'],
]:
    """
    Yield a Literal string documented with the wrong yield type.

    :yield: A value.
    :ytype: int
    """
    yield 'a]'


def yieldAndReturnAnnotatedHash() -> Generator[
    int,
    None,
    Annotated[int, '#x'],
]:
    """
    Yield an int, and return an Annotated int.

    :return: A value.
    :rtype: Annotated[int, '#x']
    :yield: A value.
    :ytype: int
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

    :return: A value.
    :rtype: Literal['a]', 'b']
    :yield: A value.
    :ytype: Annotated[int, #x]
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

    :return: A value.
    :rtype: str
    :yield: A value.
    :ytype: int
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

    :return: A value.
    :rtype: tuple[Annotated[int, '#x'], str]
    :yield: A value.
    :ytype: int
    """
    yield 1
    return 1, 'a'
