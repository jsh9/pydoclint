from typing import Literal


def hashInDefault(color: str = '#1f77b4') -> None:
    """
    The documented default is wrong. It starts with `#`, which is part of the
    string, not the start of a comment, so this must get DOC105.

    Parameters
    ----------
    color : str, default='#ff0000'
        The color.
    """


def defaultWrittenDifferently(count: int, ratio=0.00001) -> None:
    """
    `ratio` has no type, only a default. The documented default is written as
    in the code (`0.00001`), while pydoclint reads the code's default as
    `1e-05`. It's the same value, so this must not get DOC105. (It gets
    DOC107/DOC110 because `ratio` has no type hint.)

    Parameters
    ----------
    count : int
        The count.
    ratio : , default=0.00001
        The ratio.
    """


def oneOfTwoDefaultsWrong(count: int, ratio=0.00001, size=3) -> None:
    """
    `ratio` and `size` have no type, only a default. The documented default of
    `ratio` is equal (written differently) and that of `size` is wrong, so
    DOC105 must list only `size`. (DOC107/DOC110 are for the missing types.)

    Parameters
    ----------
    count : int
        The count.
    ratio : , default=0.00001
        The ratio.
    size : , default=4
        The size.
    """


def hashInReturnType() -> Literal['#a', '#b']:
    """
    The documented return type is wrong. Its `#` is part of a string, not the
    start of a comment, so this must get DOC203.

    Returns
    -------
    Literal['#a', '#c']
        A value.
    """
    return '#a'


def bracketInReturnType() -> Literal['a]b', 'c']:
    """
    The documented return type is right. The `]` inside quotes doesn't end the
    `Literal`, and the comment is ignored, so this must not get DOC203.

    Returns
    -------
    Literal['a]b', 'c']  # noqa
        A value.
    """
    return 'c'


def equalListDefaults(colors: list[str] = ['#fff', 'LIME']) -> None:
    """
    The documented default is the same list, only without a space. So this must
    not get DOC105.

    Parameters
    ----------
    colors : list[str], default=['#fff','LIME']
        The colors.
    """


def oneOfThreeTypesWrong(a: int, b: 'Foo', c: str) -> None:
    """
    Only the type of `c` is wrong, so DOC105 must list only `c`.

    Parameters
    ----------
    a : `int`
        A.
    b : Foo
        B.
    c : float
        C.
    """


class HashInClassAttribute:
    """
    The documented default of the class attribute is wrong. Its `#` is part of
    a string, not the start of a comment, so this must get DOC605.

    Attributes
    ----------
    color : str, default='#000'
        The color.
    """

    color: str = '#fff'
