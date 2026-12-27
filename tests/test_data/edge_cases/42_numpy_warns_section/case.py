# A "Warns" section documents warnings, not exceptions, so its items
# should not be treated as part of the "Raises" section.
# See https://github.com/jsh9/pydoclint/issues/262
import warnings


def onlyWarns(value: int) -> None:
    """
    Check a value.

    Parameters
    ----------
    value : int
        The value.

    Warns
    -----
    UserWarning
        If the value is negative.
    """
    if value < 0:
        warnings.warn('negative', UserWarning)


def raisesAndWarns(value: int) -> None:
    """
    Check a value.

    Parameters
    ----------
    value : int
        The value.

    Raises
    ------
    ValueError
        If the value is zero.

    Warns
    -----
    UserWarning
        If the value is negative.
    """
    if value == 0:
        raise ValueError('zero')

    if value < 0:
        warnings.warn('negative', UserWarning)


def raisesButOnlyWarnsIsDocumented(value: int) -> None:
    """
    Check a value.

    Parameters
    ----------
    value : int
        The value.

    Warns
    -----
    UserWarning
        If the value is negative.
    """
    if value == 0:
        raise ValueError('zero')

    if value < 0:
        warnings.warn('negative', UserWarning)


class WarnsOnInit:
    """
    A class.

    Parameters
    ----------
    value : int
        The value.

    Warns
    -----
    UserWarning
        If the value is negative.
    """

    def __init__(self, value: int) -> None:
        if value < 0:
            warnings.warn('negative', UserWarning)

        self.value = value
