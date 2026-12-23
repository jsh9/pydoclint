# See https://github.com/jsh9/pydoclint/issues/343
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
