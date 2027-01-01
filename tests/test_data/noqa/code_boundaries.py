"""
Functions that check which codes in a `# noqa` comment count.

`arg2` is missing from every docstring, so without a comment each function
violates both DOC101 and DOC103. The first line of each docstring says which of
the two pydoclint must still report, and why.

The rule is the same as in flake8: the codes come right after the colon,
separated by commas or whitespace, and the list ends at the first thing that is
not a code. The last three functions are the only ones for which flake8 gives
another result: it treats a comment without a list of codes as a blanket
`# noqa`, which suppresses everything.

Each comment is on both lines where it can live (the definition, and the end of
the docstring), so the expected result is the same for both values of
`--native-mode-noqa-location`.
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


def commaBetweenCodes(arg1: int, arg2: int) -> None:  # noqa: DOC101, DOC103
    """Report nothing, because a comma separates codes.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101, DOC103
    pass


def spaceBetweenCodes(arg1: int, arg2: int) -> None:  # noqa: DOC101 DOC103
    """Report nothing, because whitespace separates codes.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101 DOC103
    pass


def prefix(arg1: int, arg2: int) -> None:  # noqa: DOC1
    """Report nothing, because DOC1 covers every DOC1xx code.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC1
    pass


def placeholder(arg1: int, arg2: int) -> None:  # noqa: DOC1xx
    """Report nothing, because the list ends before "xx", and DOC1 is a prefix.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC1xx
    pass


def codeAfterPlaceholder(arg1: int, arg2: int) -> None:  # noqa: DOC2xx, DOC101
    """Report DOC101 and DOC103, because the list ends before "xx".

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC2xx, DOC101
    pass


def otherLinterCodeFirst(arg1: int, arg2: int) -> None:  # noqa: F401, DOC103
    """Report only DOC101, because F401 is a code and continues the list.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: F401, DOC103
    pass


def reasonAfterCodes(arg1: int, arg2: int) -> None:  # noqa: DOC101, DOC103 reason
    """Report nothing, because the reason comes after both codes.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101, DOC103 reason
    pass


def wordBetweenCodes(arg1: int, arg2: int) -> None:  # noqa: DOC101 and DOC103
    """Report only DOC103, because the list ends before "and".

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101 and DOC103
    pass


def semicolonBetweenCodes(arg1: int, arg2: int) -> None:  # noqa: DOC101;DOC103
    """Report only DOC103, because the list ends before the semicolon.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101;DOC103
    pass


def nonAsciiBetweenCodes(arg1: int, arg2: int) -> None:  # noqa: DOC101éDOC103
    """Report only DOC103, because the list ends before "é".

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101éDOC103
    pass


def nonAsciiAfterCodes(arg1: int, arg2: int) -> None:  # noqa: DOC101, DOC103élan
    """Report nothing, because the list ends before "é", after both codes.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101, DOC103élan
    pass


def nothingBetweenCodes(arg1: int, arg2: int) -> None:  # noqa: DOC101DOC103
    """Report DOC101 and DOC103, because DOC101DOC103 is one unknown code.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101DOC103
    pass


def tooManyDigits(arg1: int, arg2: int) -> None:  # noqa: DOC1010, DOC103
    """Report only DOC101, because DOC1010 is another code.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC1010, DOC103
    pass


def letterBeforeCode(arg1: int, arg2: int) -> None:  # noqa: XDOC101, DOC103
    """Report only DOC101, because XDOC101 is another code.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: XDOC101, DOC103
    pass


def secondNoqa(arg1: int, arg2: int) -> None:  # noqa: E501  # noqa: DOC101
    """Report DOC101 and DOC103, because only the first "# noqa" is read.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: E501  # noqa: DOC101
    pass


def noqaInTextBefore(arg1: int, arg2: int) -> None:  # see the noqa docs  # noqa: DOC101
    """Report only DOC103, because "# noqa" is read, not the word before it.

    Args:
        arg1 (int): Documented argument.

    """  # see the noqa docs  # noqa: DOC101
    pass


def reasonBeforeCodes(arg1: int, arg2: int) -> None:  # noqa: reason DOC101, DOC103
    """Report DOC101 and DOC103, because no code follows the colon.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: reason DOC101, DOC103
    pass


def nonAsciiBeforeCode(arg1: int, arg2: int) -> None:  # noqa: éDOC101
    """Report DOC101 and DOC103, because no code follows the colon.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: éDOC101
    pass


def noCodes(arg1: int, arg2: int) -> None:  # noqa
    """Report DOC101 and DOC103, because the comment has no codes.

    Args:
        arg1 (int): Documented argument.

    """  # noqa
    pass
