# See https://github.com/jsh9/pydoclint/issues/343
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
