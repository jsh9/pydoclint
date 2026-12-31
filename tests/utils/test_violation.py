from pydoclint.utils.violation import Violation


def testAppendNote() -> None:
    """
    Test that appendNote() puts the note at the end of the message, after the
    details that are already there, and doesn't change the original violation.
    """
    original = Violation(code=203, line=7, msgPrefix='Function `f`')
    detailed = original.appendMoreMsg('Some details.')
    noted = detailed.appendNote('(A note.)')

    assert noted.line == 7
    assert str(noted) == (
        'DOC203: Function `f` return type(s) in docstring not consistent with'
        ' the return annotation. Some details. (A note.)'
    )
    assert str(detailed) == (
        'DOC203: Function `f` return type(s) in docstring not consistent with'
        ' the return annotation. Some details.'
    )
