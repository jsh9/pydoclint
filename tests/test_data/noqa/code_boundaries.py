"""
Functions that check which part of a `# noqa` comment counts as a code.

`arg2` is missing from every docstring, so without a comment each function
violates both DOC101 and DOC103. The first line of each docstring says which of
the two pydoclint must still report, and why.

Each comment is on both lines where it can live (the definition, and the end of
the docstring), so the expected result is the same for both values of
`--native-mode-noqa-location`.

The "nonAscii" functions put "é" directly next to a code. It stands for text in
languages written without spaces between words. Python's regex counts all such
characters as word characters, so there is no word boundary next to the code.
"""


def noComment(arg1: int, arg2: int) -> None:
    """Report DOC101 and DOC103, because there is no comment.

    Args:
        arg1 (int): Documented argument.

    """
    pass


def exactCode(arg1: int, arg2: int) -> None:  # noqa: DOC101
    """Report only DOC103, because the comment names only DOC101.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101
    pass


def exactCodes(arg1: int, arg2: int) -> None:  # noqa: DOC101, DOC103
    """Report nothing, because the comment names both codes.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101, DOC103
    pass


def prefix(arg1: int, arg2: int) -> None:  # noqa: DOC1
    """Report nothing, because DOC1 covers every DOC1xx code.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC1
    pass


def placeholder(arg1: int, arg2: int) -> None:  # noqa: DOC1xx
    """Report nothing, because DOC1xx means the same as DOC1.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC1xx
    pass


def placeholderOfOtherCategory(arg1: int, arg2: int) -> None:  # noqa: DOC2xx
    """Report DOC101 and DOC103, because DOC2xx covers neither.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC2xx
    pass


def tooManyDigits(arg1: int, arg2: int) -> None:  # noqa: DOC1010, DOC1030
    """Report DOC101 and DOC103, because DOC1010 is not DOC101.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC1010, DOC1030
    pass


def otherLinterCode(arg1: int, arg2: int) -> None:  # noqa: XDOC101, XDOC103
    """Report DOC101 and DOC103, because XDOC101 is not DOC101.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: XDOC101, XDOC103
    pass


def validAfterTooManyDigits(arg1: int, arg2: int) -> None:  # noqa: DOC1010, DOC103
    """Report only DOC101, because DOC1010 is ignored but DOC103 is not.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC1010, DOC103
    pass


def nonAsciiAfterCode(arg1: int, arg2: int) -> None:  # noqa: DOC101, DOC103élan
    """Report nothing, because "é" ends the code, unlike a digit.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101, DOC103élan
    pass


def nonAsciiBeforeCode(arg1: int, arg2: int) -> None:  # noqa: caféDOC103
    """Report only DOC101, because DOC103 may directly follow "é".

    Args:
        arg1 (int): Documented argument.

    """  # noqa: caféDOC103
    pass


def nonAsciiBetweenCodes(arg1: int, arg2: int) -> None:  # noqa: DOC101éDOC103
    """Report nothing, because "é" separates the two codes.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101éDOC103
    pass
