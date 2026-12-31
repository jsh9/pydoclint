"""
Every function has the same comment on both lines where noqa can live, so that
both values of `--native-mode-noqa-location` must give the same results.
"""


def noComment(arg1: int, arg2: int) -> None:
    """Do something.

    Args:
        arg1 (int): Documented argument.

    """
    pass


def exactCode(arg1: int, arg2: int) -> None:  # noqa: DOC101
    """Do something.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101
    pass


def exactCodes(arg1: int, arg2: int) -> None:  # noqa: DOC101, DOC103
    """Do something.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101, DOC103
    pass


def prefix(arg1: int, arg2: int) -> None:  # noqa: DOC1
    """Do something.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC1
    pass


def placeholder(arg1: int, arg2: int) -> None:  # noqa: DOC1xx
    """Do something.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC1xx
    pass


def placeholderOfOtherCategory(arg1: int, arg2: int) -> None:  # noqa: DOC2xx
    """Do something.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC2xx
    pass


def tooManyDigits(arg1: int, arg2: int) -> None:  # noqa: DOC1010, DOC1030
    """Do something.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC1010, DOC1030
    pass


def otherLinterCode(arg1: int, arg2: int) -> None:  # noqa: XDOC101, XDOC103
    """Do something.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: XDOC101, XDOC103
    pass


def validAfterTooManyDigits(arg1: int, arg2: int) -> None:  # noqa: DOC1010, DOC103
    """Do something.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC1010, DOC103
    pass


def nonAsciiAfterCode(arg1: int, arg2: int) -> None:  # noqa: DOC101,DOC103这里不需要
    """Do something.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101,DOC103这里不需要
    pass


def nonAsciiBeforeCode(arg1: int, arg2: int) -> None:  # noqa: 忽略DOC103
    """Do something.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: 忽略DOC103
    pass


def nonAsciiBetweenCodes(arg1: int, arg2: int) -> None:  # noqa: DOC101和DOC103
    """Do something.

    Args:
        arg1 (int): Documented argument.

    """  # noqa: DOC101和DOC103
    pass
