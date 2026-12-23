# See https://github.com/jsh9/pydoclint/issues/343
from collections.abc import AsyncGenerator, Generator, Iterator
from typing import Annotated, Literal


def returnAnnotatedHash() -> Annotated[int, "#x"]:
    """
    Return an Annotated int whose metadata contains ``#``.

    Returns:
        Annotated[int, "#x"]: A value.
    """
    return 1


def returnLiteralBracket() -> Literal['a]', 'b']:
    """
    Return a Literal string containing ``]``.

    Returns:
        Literal['a]', 'b']: A token.
    """
    return 'a]'


def returnMismatchedAnnotatedHash() -> Annotated[int, '#x']:
    """
    Return an Annotated int documented with the wrong return type.

    Returns:
        str: Wrong type.
    """
    return 1


def returnMismatchedLiteralBracket() -> Literal['a]', 'b']:
    """
    Return a Literal string documented with the wrong return type.

    Returns:
        str: Wrong type.
    """
    return 'a]'


def returnTupleWithQuotedChars() -> tuple[
    Annotated[int, '#x'],
    Literal['a]', 'b'],
]:
    """
    Return a tuple whose elements contain ``#`` and ``]`` in strings.

    Returns:
        tuple[Annotated[int, '#x'], Literal['a]', 'b']]: Both elements.
    """
    return 1, 'a]'


def returnMismatchedTupleWithQuotedChars() -> tuple[
    Literal['a]', 'b'],
    Annotated[int, '#x'],
]:
    """
    Return a tuple documented with the wrong return type.

    Returns:
        str: Wrong type.
    """
    return 'a]', 1


def returnForwardReferenceTuple() -> "tuple[Annotated[int, '#x'], str]":
    """
    Return a tuple whose whole annotation is a forward reference.

    Returns:
        tuple[Annotated[int, '#x'], str]: Both elements.
    """
    return 1, 'a'


class MyClass:
    """A class with methods."""

    def returnAnnotatedHash(self) -> Annotated[int, '#x']:
        """
        Return an Annotated int whose metadata contains ``#``.

        Returns:
            Annotated[int, '#x']: A value.
        """
        return 1

    async def returnLiteralBracket(self) -> Literal['a]', 'b']:
        """
        Return a Literal string documented with the wrong return type.

        Returns:
            int: Wrong type.
        """
        return 'a]'


def yieldAnnotatedHash() -> Iterator[Annotated[int, '#x']]:
    """
    Yield an Annotated int, documented without quotes.

    Yields:
        Annotated[int, #x]: A value.
    """
    yield 1


def yieldAnnotatedHashWithQuotes() -> Iterator[Annotated[int, '#x']]:
    """
    Yield an Annotated int, documented with quotes.

    This is DOC404 because yield types are compared as text, and the yield type
    from the signature has no quotes.

    Yields:
        Annotated[int, '#x']: A value.
    """
    yield 1


def yieldWithoutYieldsSection(arg1: int) -> Iterator[Annotated[int, '#x']]:
    """
    Yield an Annotated int, without a "Yields" section in the docstring.

    Args:
        arg1 (int): An argument.
    """
    yield arg1


async def asyncYieldWithoutYieldsSection(arg1: int) -> AsyncGenerator[
    Literal['a]', 'b'],
    None,
]:
    """
    Yield a Literal string, without a "Yields" section in the docstring.

    Args:
        arg1 (int): An argument.
    """
    yield 'a]'


def yieldNothingWithoutYieldsSection(arg1: int) -> Generator[
    None,
    Annotated[int, '#x'],
    None,
]:
    """
    Yield None, which doesn't need a "Yields" section in the docstring.

    Args:
        arg1 (int): An argument.
    """
    print(arg1)
    yield


def yieldMismatchedAnnotatedHash() -> Iterator[Annotated[int, '#x']]:
    """
    Yield an Annotated int documented with the wrong yield type.

    Yields:
        str: A value.
    """
    yield 1


def yieldLiteralBracket() -> Generator[Literal['a]', 'b'], None, None]:
    """
    Yield a Literal string containing ``]``.

    Yields:
        Literal['a], b]: A value.
    """
    yield 'a]'


def yieldMismatchedLiteralBracket() -> Generator[Literal['a]', 'b']]:
    """
    Yield a Literal string documented with the wrong yield type.

    Yields:
        str: A value.
    """
    yield 'a]'


async def asyncYieldAnnotatedHash() -> AsyncGenerator[
    Annotated[int, '#x'],
    None,
]:
    """
    Yield an Annotated int from an async generator.

    Yields:
        Annotated[int, #x]: A value.
    """
    yield 1


async def asyncYieldMismatchedLiteralBracket() -> AsyncGenerator[
    Literal['a]', 'b'],
]:
    """
    Yield a Literal string documented with the wrong yield type.

    Yields:
        int: A value.
    """
    yield 'a]'


def yieldAndReturnAnnotatedHash() -> Generator[
    int,
    None,
    Annotated[int, '#x'],
]:
    """
    Yield an int, and return an Annotated int.

    Yields:
        int: A value.

    Returns:
        Annotated[int, '#x']: A value.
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

    Yields:
        Annotated[int, #x]: A value.

    Returns:
        Literal['a]', 'b']: A value.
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

    Yields:
        int: A value.

    Returns:
        str: A value.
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

    Yields:
        int: A value.

    Returns:
        tuple[Annotated[int, '#x'], str]: A value.
    """
    yield 1
    return 1, 'a'
