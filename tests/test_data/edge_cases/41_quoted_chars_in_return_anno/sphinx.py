# See https://github.com/jsh9/pydoclint/issues/343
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
