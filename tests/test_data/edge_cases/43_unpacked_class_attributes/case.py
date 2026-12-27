# Class attributes assigned by unpacking into a list, a starred name, or a
# nested tuple are documented by their plain names.


class ListTarget:
    """
    A class.

    Attributes
    ----------
    a
        The a.
    b
        The b.
    """

    [a, b] = 1, 2


class StarredTarget:
    """
    A class.

    Attributes
    ----------
    a
        The a.
    b
        The b.
    """

    a, *b = 1, 2, 3


class NestedTarget:
    """
    A class.

    Attributes
    ----------
    a
        The a.
    b
        The b.
    c
        The c.
    """

    (a, b), c = (1, 2), 3


class ChainedTargets:
    """
    A class.

    Attributes
    ----------
    a
        The a.
    b
        The b.
    c
        The c.
    d
        The d.
    """

    a, b = [c, *d] = 1, 2
