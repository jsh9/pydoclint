# See `google.py` for what the note is and when a violation has it. In a stub
# file, a violation can have the note even though the body has no "yield"
# statements: the "Yields" section shows that the function yields.

import typing


def wrongReturnType(n: int) -> typing.Generator[int, None, str]:
    """Yield numbers and return a value.

    Expected violations:
        - DOC203
        - DOC403 (with the note)

    Writing `Generator` doesn't fix DOC203, because the "Returns" section says
    `int` instead of `str`.

    Args:
        n (int): A number.

    Returns:
        int: A number.

    Yields:
        int: A number.
    """
    ...


def noYieldsSection(n: int) -> typing.Iterator[int]:
    """Do something with numbers.

    Expected violations:
        - DOC201
        - DOC203

    Neither has the note, because nothing shows that this function yields.

    Args:
        n (int): A number.
    """
    ...
