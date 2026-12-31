from typing import Generator, Iterator


def generatorWithReturnValue() -> Generator[int, None, str]:
    """
    This is annotated as DOC405 asks, so it must not get DOC405.

    That holds whether or not yield types and return types are checked.

    :yield: The number.
    :ytype: int
    :return: The label.
    :rtype: str
    """
    yield 1
    return 'done'


def iteratorWithReturnValue() -> Iterator[int]:
    """
    This returns a value, which an Iterator can't, so it gets DOC405.

    It gets DOC405 once, whether or not yield types and return types are
    checked.

    :yield: The number.
    :ytype: int
    :return: The label.
    :rtype: str
    """
    yield 1
    return 'done'


def unannotatedWithReturnValue():
    """
    This has no return annotation, so it gets DOC405 for its yields.

    It gets DOC405 whether or not yield types are checked, and DOC201 because
    it returns a value but has no "Returns" section.

    :yield: The number.
    :ytype: int
    """
    yield 1
    return 2
