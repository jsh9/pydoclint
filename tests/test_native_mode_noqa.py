from collections import Counter
from pathlib import Path

import pytest
from click.testing import CliRunner

from pydoclint.main import _checkFile
from pydoclint.main import main as cliMain
from tests.test_flake8_entry import runRealFlake8

DATA_DIR = Path(__file__).parent / 'test_data' / 'noqa'
STYLES = ('google', 'numpy', 'sphinx')


@pytest.mark.parametrize('style', STYLES)
def testNativeModeDocstringNoqa(style: str) -> None:
    violations = _checkFile(
        filename=DATA_DIR / f'sample_{style}.py',
        style=style,
        nativeModeNoqaLocation='docstring',
    )

    messages = [str(v) for v in violations]
    codes = Counter(v.fullErrorCode for v in violations)

    assert all('funcDocstringComment' not in msg for msg in messages)
    assert any('funcDefinitionComment' in msg for msg in messages)
    assert codes == Counter({'DOC101': 2, 'DOC103': 2})


@pytest.mark.parametrize('style', STYLES)
def testNativeModeDefinitionNoqa(style: str) -> None:
    violations = _checkFile(
        filename=DATA_DIR / f'sample_{style}.py',
        style=style,
        nativeModeNoqaLocation='definition',
    )

    messages = [str(v) for v in violations]
    codes = Counter(v.fullErrorCode for v in violations)

    assert any('funcDocstringComment' in msg for msg in messages)

    funcDefinitionCodes = {
        v.fullErrorCode
        for v in violations
        if 'funcDefinitionComment' in str(v)
    }

    assert funcDefinitionCodes == {'DOC101'}
    assert codes == Counter({'DOC101': 3, 'DOC103': 2})


@pytest.mark.parametrize('style', STYLES)
def testNativeModeCliDocstringNoqa(style: str) -> None:
    runner = CliRunner()
    result = runner.invoke(
        cliMain,
        [
            '--quiet',
            '--check-arg-defaults=False',
            '--require-return-section-when-returning-nothing=False',
            f'--style={style}',
            '--native-mode-noqa-location=docstring',
            '--exclude=',
            str(DATA_DIR / f'sample_{style}.py'),
        ],
    )

    assert result.exit_code == 1
    assert 'funcDocstringComment' not in result.output
    assert 'funcDefinitionComment' in result.output


@pytest.mark.parametrize('style', STYLES)
def testNativeModeCliDefinitionNoqa(style: str) -> None:
    runner = CliRunner()
    result = runner.invoke(
        cliMain,
        [
            '--quiet',
            '--check-arg-defaults=False',
            '--require-return-section-when-returning-nothing=False',
            f'--style={style}',
            '--native-mode-noqa-location=definition',
            '--exclude=',
            str(DATA_DIR / f'sample_{style}.py'),
        ],
    )

    assert result.exit_code == 1
    assert 'funcDocstringComment' in result.output
    assert 'DOC103: Function `funcDefinitionComment`' not in result.output
    assert 'DOC101: Function `funcDefinitionComment`' in result.output


@pytest.mark.parametrize('location', ['docstring', 'definition'])
def testNativeModeNoqaCodeBoundaries(location: str) -> None:
    """
    Ensure native mode reports exactly the violations that the docstrings in
    ``code_boundaries.py`` ask for, with both values of
    ``--native-mode-noqa-location``.

    For example, the comment of ``wordBetweenCodes`` only suppresses DOC101, so
    only DOC103 must be reported.
    """
    violations = _checkFile(
        filename=DATA_DIR / 'code_boundaries.py',
        style='google',
        nativeModeNoqaLocation=location,
    )
    assert list(map(str, violations)) == [
        'DOC101: Function `noComment`: Docstring contains fewer arguments than in function signature.',
        'DOC103: Function `noComment`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'DOC103: Function `exactCode`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'DOC101: Function `codeAfterPlaceholder`: Docstring contains fewer arguments than in function signature.',
        'DOC103: Function `codeAfterPlaceholder`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'DOC101: Function `otherLinterCodeFirst`: Docstring contains fewer arguments than in function signature.',
        'DOC103: Function `wordBetweenCodes`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'DOC103: Function `semicolonBetweenCodes`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'DOC103: Function `nonAsciiBetweenCodes`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'DOC101: Function `nothingBetweenCodes`: Docstring contains fewer arguments than in function signature.',
        'DOC103: Function `nothingBetweenCodes`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'DOC101: Function `tooManyDigits`: Docstring contains fewer arguments than in function signature.',
        'DOC101: Function `letterBeforeCode`: Docstring contains fewer arguments than in function signature.',
        'DOC101: Function `secondNoqa`: Docstring contains fewer arguments than in function signature.',
        'DOC103: Function `secondNoqa`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'DOC103: Function `noqaInTextBefore`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'DOC101: Function `reasonBeforeCodes`: Docstring contains fewer arguments than in function signature.',
        'DOC103: Function `reasonBeforeCodes`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'DOC101: Function `nonAsciiBeforeCode`: Docstring contains fewer arguments than in function signature.',
        'DOC103: Function `nonAsciiBeforeCode`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'DOC101: Function `noCodes`: Docstring contains fewer arguments than in function signature.',
        'DOC103: Function `noCodes`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
    ]


def testFlake8NoqaCodeBoundaries(tmp_path: Path) -> None:
    """
    Ensure real flake8 reports the same violations for ``code_boundaries.py``
    as native mode does in ``testNativeModeNoqaCodeBoundaries``, except for the
    last three functions.

    Their comments have no list of codes, such as ``# noqa``. flake8 suppresses
    everything then, but native mode suppresses nothing.
    """
    result = runRealFlake8(
        tmp_path,
        sourcePath=DATA_DIR / 'code_boundaries.py',
        configLines=['style = google'],
    )
    assert result.stdout.splitlines() == [
        'sample.py:20:1: DOC101 Function `noComment`: Docstring contains fewer arguments than in function signature.',
        'sample.py:20:1: DOC103 Function `noComment`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'sample.py:30:1: DOC103 Function `exactCode`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'sample.py:80:1: DOC101 Function `codeAfterPlaceholder`: Docstring contains fewer arguments than in function signature.',
        'sample.py:80:1: DOC103 Function `codeAfterPlaceholder`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'sample.py:90:1: DOC101 Function `otherLinterCodeFirst`: Docstring contains fewer arguments than in function signature.',
        'sample.py:110:1: DOC103 Function `wordBetweenCodes`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'sample.py:120:1: DOC103 Function `semicolonBetweenCodes`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'sample.py:130:1: DOC103 Function `nonAsciiBetweenCodes`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'sample.py:150:1: DOC101 Function `nothingBetweenCodes`: Docstring contains fewer arguments than in function signature.',
        'sample.py:150:1: DOC103 Function `nothingBetweenCodes`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'sample.py:160:1: DOC101 Function `tooManyDigits`: Docstring contains fewer arguments than in function signature.',
        'sample.py:170:1: DOC101 Function `letterBeforeCode`: Docstring contains fewer arguments than in function signature.',
        'sample.py:180:1: DOC101 Function `secondNoqa`: Docstring contains fewer arguments than in function signature.',
        'sample.py:180:1: DOC103 Function `secondNoqa`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
        'sample.py:190:1: DOC103 Function `noqaInTextBefore`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [arg2: int].',
    ]
