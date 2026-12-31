# pydoclint recognizes `Iterator[int]`, but not `typing.Iterator[int]`. So every
# function in this file gets violations. Some of them end with this note:
#
#     (Note: pydoclint only recognizes the bare name `Iterator`, not
#     `typing.Iterator`. [...] please import it directly and write `Iterator`
#     instead.)
#
# A violation should have the note only if following it helps, that is, if the
# violation goes away after `typing.Iterator` is changed to `Iterator`. The
# docstring of each function says which of its violations go away, and why the
# others don't.

import typing
from abc import ABC, abstractmethod


def noYieldsSection(n: int) -> typing.Iterator[int]:
    """Yield numbers.

    Writing `Iterator` fixes DOC201 and DOC203. It doesn't fix DOC402 and
    DOC404, because this docstring has no "Yields" section.

    Args:
        n (int): A number.
    """
    yield n


def wrongYieldType(n: int) -> typing.Iterator[int]:
    """Yield numbers.

    Writing `Iterator` fixes DOC201, DOC203, and DOC403. It doesn't fix DOC404,
    because the "Yields" section says `str` instead of `int`.

    Args:
        n (int): A number.

    Yields:
        str: A number.
    """
    yield n


def yieldNothing(n: int) -> typing.Generator[None]:
    """Yield nothing.

    Writing `Generator` fixes all the violations, because a function annotated
    with `Generator[None]` doesn't need a "Yields" section.

    Args:
        n (int): A number.
    """
    yield


def earlyReturn(n: int) -> typing.Iterator[int]:
    """Yield numbers, unless there are none.

    Writing `Iterator` fixes the only violation, DOC405.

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

    Writing `Generator` fixes DOC405. It doesn't fix DOC201, because this
    docstring has no "Returns" section.

    Args:
        n (int): A number.

    Yields:
        int: A number.
    """
    yield n
    return 'done'


def needsGenerator(n: int) -> typing.Iterator[int]:
    """Yield numbers and return a value.

    No violation should have the note. A function that yields and returns a
    value has to be annotated with `Generator`, so `Iterator` is wrong too.

    Args:
        n (int): A number.

    Yields:
        int: A number.
    """
    yield n
    return 'done'


def returnIterator(n: int) -> typing.Iterator[int]:
    """Return an iterator.

    No violation should have the note. This function doesn't yield, so the
    mistake is the "Yields" section, not the annotation.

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

        Writing `Iterator` fixes all the violations. An abstract method doesn't
        need a real body, so the "Yields" section is enough to show that it
        yields.

        Args:
            n (int): A number.

        Yields:
            int: A number.
        """

    @abstractmethod
    def realBody(self, n: int) -> typing.Iterator[int]:
        """Return an iterator.

        No violation should have the note. This abstract method has a real body,
        which doesn't yield, so the mistake is the "Yields" section.

        Args:
            n (int): A number.

        Yields:
            int: A number.
        """
        return iter([n])
