# pydoclint recognizes `Iterator[int]`, but not `typing.Iterator[int]`. So the
# functions in this file get violations, unless their docstrings say otherwise.
# Some of the violations end with this note:
#
#     (Note: pydoclint only recognizes the bare name `Iterator`, not
#     `typing.Iterator`. [...] please import it using "from collections.abc
#     import Iterator" and write `Iterator` instead.)
#
# A violation has the note if both of these are true:
#
# - The violation goes away after `typing.Iterator` is changed to `Iterator`.
# - The function yields, and `Iterator` is a correct annotation for it. (If the
#   function also returns a value, only `Generator` is correct.)
#
# The docstring of each function lists its expected violations, and says which
# of them have the note and why.

import typing
from abc import ABC, abstractmethod


def noYieldsSection(n: int) -> typing.Iterator[int]:
    """Yield numbers.

    Expected violations:
        - DOC201 (with the note)
        - DOC203 (with the note)
        - DOC402
        - DOC404

    Writing `Iterator` doesn't fix DOC402 and DOC404, because this docstring
    has no "Yields" section.

    Args:
        n (int): A number.
    """
    yield n


def wrongYieldType(n: int) -> typing.Iterator[int]:
    """Yield numbers.

    Expected violations:
        - DOC201 (with the note)
        - DOC203 (with the note)
        - DOC403 (with the note)
        - DOC404

    Writing `Iterator` doesn't fix DOC404, because the "Yields" section says
    `str` instead of `int`.

    Args:
        n (int): A number.

    Yields:
        str: A number.
    """
    yield n


def yieldNothing(n: int) -> typing.Generator[None]:
    """Yield nothing.

    Expected violations:
        - DOC201 (with the note)
        - DOC203 (with the note)
        - DOC402 (with the note)
        - DOC404 (with the note)

    Writing `Generator` fixes all of them, because a function annotated with
    `Generator[None]` doesn't need a "Yields" section.

    Args:
        n (int): A number.
    """
    yield


def noSubscript(n: int) -> typing.Iterator:
    """Yield numbers.

    Expected violations:
        - DOC201 (with the note)
        - DOC203 (with the note)
        - DOC403 (with the note)
        - DOC404

    Writing `Iterator` doesn't fix DOC404, because the return annotation
    doesn't say which type is yielded.

    Args:
        n (int): A number.

    Yields:
        int: A number.
    """
    yield n


def earlyReturn(n: int) -> typing.Iterator[int]:
    """Yield numbers, unless there are none.

    Expected violations:
        - DOC405 (with the note)

    Writing `Iterator` fixes it, because the function doesn't return a value.

    Args:
        n (int): A number.

    Yields:
        int: A number.
    """
    if n == 0:
        return

    yield n


def earlyReturnWithReturnsSection(n: int) -> typing.Iterator[int]:
    """Yield numbers, unless there are none.

    Expected violations:
        - DOC405
        - DOC405 (with the note)

    pydoclint reports DOC405 once for the "Returns" section and once for the
    "Yields" section. Writing `Iterator` only fixes the second one. For the
    "Returns" section, the annotation would have to be `Generator`.

    Args:
        n (int): A number.

    Returns:
        None: Nothing.

    Yields:
        int: A number.
    """
    if n == 0:
        return

    yield n


def returnNone(n: int) -> typing.Generator[int, None, None]:
    """Yield numbers and return `None`.

    Expected violations:
        - DOC201 (with the note)
        - DOC405 (with the note)

    Writing `Generator` fixes both, because pydoclint then knows that the
    return type is `None`, which doesn't need a "Returns" section.

    Args:
        n (int): A number.

    Yields:
        int: A number.
    """
    yield n
    return None


def noReturnsSection(n: int) -> typing.Generator[int, None, str]:
    """Yield numbers and return a value.

    Expected violations:
        - DOC201
        - DOC405 (with the note)

    Writing `Generator` doesn't fix DOC201, because this docstring has no
    "Returns" section.

    Args:
        n (int): A number.

    Yields:
        int: A number.
    """
    yield n
    return 'done'


def needsGenerator(n: int) -> typing.Iterator[int]:
    """Yield numbers and return a value.

    Expected violations:
        - DOC201
        - DOC405

    Neither has the note. A function that yields and returns a value has to be
    annotated with `Generator`, so `Iterator` is wrong too.

    Args:
        n (int): A number.

    Yields:
        int: A number.
    """
    yield n
    return 'done'


def mixedReturns(n: int) -> typing.Iterator[int]:
    """Yield numbers and return a value, unless there are none.

    Expected violations:
        - DOC405

    It doesn't have the note. One of the "return" statements has a value, so
    the function has to be annotated with `Generator`, as above.

    Args:
        n (int): A number.

    Yields:
        int: A number.
    """
    if n == 0:
        return

    yield n
    return 'done'


def wholeAnnotationAsReturnType(n: int) -> typing.Iterator[int]:
    """Yield numbers.

    Expected violations:
        - DOC203 (with the note)
        - DOC403 (with the note)
        - DOC404 (with the note)

    Writing `Iterator` fixes all of them. In particular, the type in the
    "Returns" section then matches the return annotation.

    Args:
        n (int): A number.

    Returns:
        Iterator[int]: An iterator.

    Yields:
        int: A number.
    """
    yield n


def returnIterator(n: int) -> typing.Iterator[int]:
    """Return an iterator.

    Expected violations:
        - DOC201
        - DOC203
        - DOC403

    None of them has the note. This function doesn't yield, so the mistake is
    the "Yields" section, not the annotation.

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

        Expected violations:
            - DOC201 (with the note)
            - DOC203 (with the note)

        Writing `Iterator` fixes both. An abstract method doesn't need a real
        body, so the "Yields" section is enough to show that it yields.

        Args:
            n (int): A number.

        Yields:
            int: A number.
        """

    @abstractmethod
    def wrongReturnsSection(self, n: int) -> typing.Iterator[int]:
        """Yield numbers.

        Expected violations:
            - DOC203

        It doesn't have the note, because writing `Iterator` doesn't fix it:
        the "Returns" section says `str` instead of `Iterator[int]`.

        Args:
            n (int): A number.

        Returns:
            str: A number.

        Yields:
            int: A number.
        """

    @abstractmethod
    def noViolations(self, n: int) -> typing.Iterator[int]:
        """Yield numbers.

        Expected violations: none.

        The "Returns" section has the whole return annotation, so there is
        nothing to report, although the annotation has a qualified name.

        Args:
            n (int): A number.

        Returns:
            typing.Iterator[int]: A number.

        Yields:
            int: A number.
        """

    @abstractmethod
    def realBody(self, n: int) -> typing.Iterator[int]:
        """Return an iterator.

        Expected violations:
            - DOC201
            - DOC203

        Neither has the note. This abstract method has a real body, which
        doesn't yield, so the mistake is the "Yields" section.

        Args:
            n (int): A number.

        Yields:
            int: A number.
        """
        return iter([n])

    def notAbstract(self, n: int) -> typing.Iterator[int]:
        """Do nothing.

        Expected violations:
            - DOC201
            - DOC203
            - DOC403

        None of them has the note. This has no body either, but it isn't an
        abstract method, so it really doesn't yield.

        Args:
            n (int): A number.

        Yields:
            int: A number.
        """
