# Each function here has a "qualified" return annotation: the type name is
# reached through a module or a module alias, as in `typing.Generator[...]`,
# `collections.abc.Iterator[...]`, or `t.Iterable[...]` after
# `import typing as t`.
#
# The other kind is an "unqualified" (bare) annotation: the name is imported
# directly, as in `from typing import Generator`, and used as `Generator[...]`.
#
# pydoclint only recognizes bare names as generators or iterators, and it
# doesn't resolve imports. So the qualified annotations here are treated as
# ordinary return types, and the generators get violations, even though their
# docstrings would be correct with bare annotations. Those violations end
# with a note that asks for the bare name. (`noneIterable` has a short
# docstring, so it is only checked when short docstrings aren't skipped.)
#
# `randomGenerator` returns a `np.random.Generator`, which is not a generator
# in the Python sense. Its missing "Returns" section is reported without the
# note, because the function neither yields nor documents yielded values.

import collections.abc
import typing
import typing as t

import numpy as np


def yieldAndReturn() -> collections.abc.Generator[int, None, str]:
    """Exercise qualified annotations.

    Check how the annotation controls yield and return documentation.

    Yields
    ------
    int
        A number.

    Returns
    -------
    str
        The final result.
    """
    yield 1
    return 'done'


def shortGenerator() -> t.Generator[int, str]:
    """Exercise qualified annotations.

    Check how the annotation controls yield and return documentation.

    Yields
    ------
    int
        A number.
    """
    yield 1


async def asyncGenerator() -> typing.AsyncGenerator[int]:
    """Exercise qualified annotations.

    Check how the annotation controls yield and return documentation.

    Yields
    ------
    int
        A number.
    """
    yield 1


def iterator() -> collections.abc.Iterator[int]:
    """Exercise qualified annotations.

    Check how the annotation controls yield and return documentation.

    Yields
    ------
    int
        A number.
    """
    yield 1


def noneIterable() -> t.Iterable[None]:
    """Exercise qualified annotations.

    Check how the annotation controls yield and return documentation.
    """
    yield None


def randomGenerator(seed: int) -> np.random.Generator:
    """Exercise qualified annotations.

    This returns a random number generator. It doesn't yield anything.

    Parameters
    ----------
    seed : int
        The seed.
    """
    return np.random.default_rng(seed)
