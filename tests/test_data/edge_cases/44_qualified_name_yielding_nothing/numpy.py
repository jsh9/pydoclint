# `t.Iterable[None]` is a qualified name, so pydoclint doesn't recognize it as
# an iterable that yields nothing. Whether the "Yields" section is required
# depends on the option `--require-yield-section-when-yielding-nothing`.
#
# Expected violations if the option is `False`. Writing `Iterable` fixes all of
# them, because no "Yields" section is required:
#     - DOC201 (with the note)
#     - DOC203 (with the note)
#     - DOC402 (with the note)
#     - DOC404 (with the note)
#
# Expected violations if the option is `True`. Writing `Iterable` doesn't fix
# DOC402 and DOC404, because the "Yields" section is required:
#     - DOC201 (with the note)
#     - DOC203 (with the note)
#     - DOC402
#     - DOC404

import typing as t


def yieldNothing(n: int) -> t.Iterable[None]:
    """Yield nothing.

    This docstring has no "Yields" section.

    Parameters
    ----------
    n : int
        A number.
    """
    yield None
