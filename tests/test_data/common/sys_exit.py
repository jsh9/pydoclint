import sys


def documented() -> None:
    """
    Terminate the process.

    Raises
    ------
    SystemExit
        Always.
    """
    sys.exit(1)


def undocumented() -> None:
    """Terminate the process."""
    sys.exit(1)


def mismatched() -> None:
    """
    Terminate the process.

    Raises
    ------
    ValueError
        Always.
    """
    sys.exit(1)
