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


# The functions below have no violations. Each of them has another kind of
# string in its return annotation.


def returnOpeningBracket() -> Annotated[int, '[']:
    """
    Return a value. Its type has an opening bracket in a string.

    :return: A value.
    :rtype: Annotated[int, '[']
    """
    return 1


def returnParenthesis() -> Annotated[int, ')']:
    """
    Return a value. Its type has a closing parenthesis in a string.

    :return: A value.
    :rtype: Annotated[int, ')']
    """
    return 1


def returnHashInTheMiddle() -> Annotated[int, 'a # b']:
    """
    Return a value. Its type has a hash between words in a string.

    :return: A value.
    :rtype: Annotated[int, 'a # b']
    """
    return 1


def returnHashNextToBracket() -> Literal['#]', ']#']:
    """
    Return a value. Its type has a hash next to a bracket in a string.

    :return: A value.
    :rtype: Literal['#]', ']#']
    """
    return 1


def returnQuoteAndBracket() -> Literal["it's]"]:
    """
    Return a value. Its type has a quote and a bracket in a string.

    :return: A value.
    :rtype: Literal["it's]"]
    """
    return 1


def returnBackslash() -> Annotated[int, '\\']:
    r"""
    Return a value. Its type has a backslash in a string.

    :return: A value.
    :rtype: Annotated[int, '\\']
    """
    return 1


def returnNonAscii() -> Annotated[int, 'é 🎉']:
    """
    Return a value. Its type has non-ASCII characters in a string.

    :return: A value.
    :rtype: Annotated[int, 'é 🎉']
    """
    return 1


def returnStringInCall() -> Annotated[int, dict(title='a]')]:
    """
    Return a value. Its type has a bracket in a string in a call.

    :return: A value.
    :rtype: Annotated[int, dict(title='a]')]
    """
    return 1


def yieldClosingBracket() -> Iterator[Annotated[int, ']']]:
    """
    Yield a value. Its type has a closing bracket in a string.

    :yield: A value.
    :ytype: Annotated[int, ]]
    """
    yield 1


def yieldBrace() -> Iterator[Annotated[int, '{']]:
    """
    Yield a value. Its type has an opening brace in a string.

    :yield: A value.
    :ytype: Annotated[int, {]
    """
    yield 1


def yieldDoubleQuotes() -> Iterator[Annotated[int, 'say "hi"']]:
    """
    Yield a value. Its type has double quotes in a string.

    :yield: A value.
    :ytype: Annotated[int, say hi]
    """
    yield 1


def yieldSeveralWords() -> Iterator[Annotated[int, 'at least one']]:
    """
    Yield a value. Its type has several words in a string.

    :yield: A value.
    :ytype: Annotated[int, at least one]
    """
    yield 1


def yieldKeyword() -> Iterator[Annotated[int, 'return']]:
    """
    Yield a value. Its type has a Python keyword in a string.

    :yield: A value.
    :ytype: Annotated[int, return]
    """
    yield 1


def yieldBytes() -> Iterator[Annotated[int, b'#]']]:
    """
    Yield a value. Its type has a hash and a bracket in a bytes literal.

    :yield: A value.
    :ytype: Annotated[int, b#]]
    """
    yield 1


def yieldAndReturnLineBreak() -> Generator[int, None, Annotated[int, 'a\nb']]:
    r"""
    Yield and return a value. Its type has a line break in a string.

    :yield: A value.
    :ytype: int
    :return: A value.
    :rtype: Annotated[int, 'a\nb']
    """
    yield 1
    return 1


def yieldAndReturnEmptyString() -> Generator[int, None, Literal['', ']']]:
    """
    Yield and return a value. Its type has an empty string.

    :yield: A value.
    :ytype: int
    :return: A value.
    :rtype: Literal['', ']']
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

    :yield: A value.
    :ytype: int
    :return: A value.
    :rtype: Annotated[int, "'''#"]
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

    :yield: A value.
    :ytype: int
    :return: A value.
    :rtype: Annotated[int, 'a' '#b']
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

    :yield: A value.
    :ytype: int
    :return: A value.
    :rtype: Annotated[int, 'tuple[int']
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

    :yield: A value.
    :ytype: int
    :return: A value.
    :rtype: Annotated[int, '#, default=3']
    """
    yield 1
    return 1
