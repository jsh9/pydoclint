import re
from collections import Counter
from pathlib import Path

import pytest
from click.testing import CliRunner

from pydoclint.main import _checkFile
from pydoclint.main import main as cliMain
from tests.test_flake8_entry import runRealFlake8

DATA_DIR = Path(__file__).parent / 'test_data' / 'noqa'
STYLES = ('google', 'numpy', 'sphinx')

# Codes that must still be reported for each function in `code_boundaries.py`
CODES_LEFT_BY_FUNCTION: dict[str, set[str]] = {
    'noComment': {'DOC101', 'DOC103'},
    'exactCode': {'DOC103'},
    'commaBetweenCodes': set(),
    'spaceBetweenCodes': set(),
    'prefix': set(),
    'placeholder': set(),
    'codeAfterPlaceholder': {'DOC101', 'DOC103'},
    'otherLinterCodeFirst': {'DOC101'},
    'reasonAfterCodes': set(),
    'wordBetweenCodes': {'DOC103'},
    'semicolonBetweenCodes': {'DOC103'},
    'nonAsciiBetweenCodes': {'DOC103'},
    'nonAsciiAfterCodes': set(),
    'nothingBetweenCodes': {'DOC101', 'DOC103'},
    'tooManyDigits': {'DOC101'},
    'letterBeforeCode': {'DOC101'},
    'reasonBeforeCodes': {'DOC101', 'DOC103'},
    'nonAsciiBeforeCode': {'DOC101', 'DOC103'},
    'noCodes': {'DOC101', 'DOC103'},
}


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


@pytest.mark.parametrize(
    ('funcName', 'expectedCodes'), CODES_LEFT_BY_FUNCTION.items()
)
@pytest.mark.parametrize('location', ['docstring', 'definition'])
def testNativeModeNoqaCodeBoundaries(
        location: str, funcName: str, expectedCodes: set[str]
) -> None:
    """
    Ensure native mode reports exactly the violations that the docstring of
    each function in ``code_boundaries.py`` says it must report, with both
    values of ``--native-mode-noqa-location``.

    For example, ``exactCode`` has the comment ``# noqa: DOC101``, so only
    DOC103 must be reported.
    """
    violations = _checkFile(
        filename=DATA_DIR / 'code_boundaries.py',
        style='google',
        nativeModeNoqaLocation=location,
    )

    codes = [v.fullErrorCode for v in violations if f'`{funcName}`' in str(v)]

    assert sorted(codes) == sorted(expectedCodes)


def testNativeModeNoqaMatchesFlake8(tmp_path: Path) -> None:
    """
    Ensure real flake8 reports the same violations as native mode for every
    function in ``code_boundaries.py``, except where flake8 takes the comment
    for a blanket suppression.
    """
    result = runRealFlake8(
        tmp_path,
        sourcePath=DATA_DIR / 'code_boundaries.py',
        configLines=['style = google'],
    )
    assert result.stderr == ''

    actual: dict[str, set[str]] = {
        funcName: set() for funcName in CODES_LEFT_BY_FUNCTION
    }
    for code, funcName in re.findall(
        r' (DOC\d{3}) Function `(\w+)`', result.stdout
    ):
        actual[funcName].add(code)

    # flake8 takes a comment without a list of codes for a blanket suppression
    blanket: dict[str, set[str]] = {
        funcName: set()
        for funcName in ('reasonBeforeCodes', 'nonAsciiBeforeCode', 'noCodes')
    }
    assert actual == CODES_LEFT_BY_FUNCTION | blanket
