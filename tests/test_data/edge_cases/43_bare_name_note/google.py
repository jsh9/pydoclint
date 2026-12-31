# Every return annotation here is a qualified name, such as `typing.Iterator`,
# that pydoclint only recognizes as a bare name (`Iterator`). A violation has a
# note that asks for the bare name only if the bare name would fix it.

import typing
from abc import ABC, abstractmethod


def noYieldsSection(n: int) -> typing.Iterator[int]:
    """Yield numbers.

    With the bare name, the "Yields" section would still be missing.

    Args:
        n (int): A number.
    """
    yield n


def wrongYieldType(n: int) -> typing.Iterator[int]:
    """Yield numbers.

    With the bare name, the yield type would still be wrong.

    Args:
        n (int): A number.

    Yields:
        str: A number.
    """
    yield n


def yieldNothing(n: int) -> typing.Generator[None]:
    """Yield nothing.

    With the bare name, no "Yields" section would be needed.

    Args:
        n (int): A number.
    """
    yield


def earlyReturn(n: int) -> typing.Iterator[int]:
    """Yield numbers, unless there are none.

    With the bare name, there would be no violations.

    Args:
        n (int): A number.

    Yields:
        int: A number.
    """
    if n == 0:
        return

    yield n


def noReturnsSection(n: int) -> typing.Generator[int, None, str]:
    """Yield numbers and return a value.

    With the bare name, the "Returns" section would still be missing.

    Args:
        n (int): A number.

    Yields:
        int: A number.
    """
    yield n
    return 'done'


def needsGenerator(n: int) -> typing.Iterator[int]:
    """Yield numbers and return a value.

    This needs a `Generator` annotation, so a bare `Iterator` is wrong too.

    Args:
        n (int): A number.

    Yields:
        int: A number.
    """
    yield n
    return 'done'


def returnIterator(n: int) -> typing.Iterator[int]:
    """Return an iterator.

    This doesn't yield, so the mistake is the "Yields" section.

    Args:
        n (int): A number.

    Yields:
        int: A number.
    """
    return iter([n])


class MyClass(ABC):
    """My class"""

    @abstractmethod
    def placeholderBody(self, n: int) -> typing.Iterator[int]:
        """Yield numbers.

        The "Yields" section shows that this yields.

        Args:
            n (int): A number.

        Yields:
            int: A number.
        """

    @abstractmethod
    def realBody(self, n: int) -> typing.Iterator[int]:
        """Return an iterator.

        The body shows that this doesn't yield.

        Args:
            n (int): A number.

        Yields:
            int: A number.
        """
        return iter([n])
