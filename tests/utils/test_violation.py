import pytest

from pydoclint.utils.violation import Violation


@pytest.mark.parametrize(
    ('violation', 'expectedBefore', 'expectedAfter'),
    [
        (
            Violation(code=201, line=7, msgPrefix='Function `f`'),
            'DOC201: Function `f` does not have a return section in docstring',
            'DOC201: Function `f` does not have a return section in docstring'
            ' (A note.)',
        ),
        (
            Violation(
                code=201,
                line=7,
                msgPrefix='Function `f`',
                msgPostfix='(A postfix.)',
            ),
            'DOC201: Function `f` does not have a return section in docstring'
            ' (A postfix.)',
            'DOC201: Function `f` does not have a return section in docstring'
            ' (A postfix.) (A note.)',
        ),
        (
            Violation(
                code=203, line=7, msgPrefix='Function `f`'
            ).appendMoreMsg('Some details.'),
            'DOC203: Function `f` return type(s) in docstring not consistent'
            ' with the return annotation. Some details.',
            'DOC203: Function `f` return type(s) in docstring not consistent'
            ' with the return annotation. Some details. (A note.)',
        ),
    ],
)
def testAppendNote(
        violation: Violation,
        expectedBefore: str,
        expectedAfter: str,
) -> None:
    """
    Test that appendNote() gives a new violation with the note at the end of
    the message, after everything that is already there, and that it doesn't
    change the original violation.
    """
    newViolation = violation.appendNote('(A note.)')
    assert newViolation.line == 7
    assert str(newViolation) == expectedAfter
    assert str(violation) == expectedBefore
