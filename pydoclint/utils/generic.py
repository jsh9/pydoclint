from __future__ import annotations

import ast
import copy
import re
import tokenize
from enum import Enum, auto
from io import StringIO
from pathlib import Path
from re import Match
from typing import TYPE_CHECKING, overload

from pydoclint.utils.method_type import MethodType
from pydoclint.utils.unparser_custom import unparseName

if TYPE_CHECKING:
    from pydoclint.utils.arg import Arg, ArgList
    from pydoclint.utils.ast_types import (
        ClassOrFunctionDef,
        FuncOrAsyncFuncDef,
    )
    from pydoclint.utils.violation import Violation


def collectFuncArgs(node: FuncOrAsyncFuncDef) -> list[ast.arg]:
    """
    Collect all arguments from a function node, and return them in their
    original order in the function signature.
    """
    allArgs: list[ast.arg] = []
    allArgs.extend(node.args.args)
    allArgs.extend(node.args.posonlyargs)
    allArgs.extend(node.args.kwonlyargs)

    if node.args.vararg is not None:
        try:
            vararg = copy.deepcopy(node.args.vararg)
        except RecursionError:
            # In rare occasions, using deepcopy could trigger recursion errors
            # if the underlying Python code is too complex. And example for
            # it is https://github.com/jsh9/pydoclint/issues/65
            vararg = copy.copy(node.args.vararg)

        # This is a hacky way to ensure that users write '*args' instead
        # of 'args' in the docstring, as per the style guide of numpy:
        # https://numpydoc.readthedocs.io/en/latest/format.html
        vararg.arg = '*' + vararg.arg

        # Not 'extend', because there can be only one vararg
        allArgs.append(vararg)

    if node.args.kwarg is not None:
        try:
            kwarg = copy.deepcopy(node.args.kwarg)
        except RecursionError:
            # In rare occasions, using deepcopy could trigger recursion errors
            # if the underlying Python code is too complex. And example for
            # it is https://github.com/jsh9/pydoclint/issues/65
            kwarg = copy.copy(node.args.kwarg)

        # This is a hacky way to ensure that users write '**kwargs' instead
        # of 'kwargs' in the docstring, as per the style guide of numpy:
        # https://numpydoc.readthedocs.io/en/latest/format.html
        kwarg.arg = '**' + kwarg.arg

        # not 'extend' because there can be only one vararg
        allArgs.append(kwarg)

    return sorted(  # sort to reconstruct the original order of arguments
        allArgs,
        key=lambda x: (x.lineno, x.col_offset),
        reverse=False,
    )


def getFunctionId(node: FuncOrAsyncFuncDef) -> tuple[int, int, str]:
    """
    Get unique identifier of a function def. We also need line and column
    number because different function can have identical names.

    Note: this function is no longer used by the actual code, but it is still
    used in unit tests. That's why we did not remove it.
    """
    return node.lineno, node.col_offset, node.name


def detectMethodType(node: FuncOrAsyncFuncDef) -> MethodType:
    """
    Detect whether the function def is an instance method, a classmethod, or a
    staticmethod.
    """
    if len(node.decorator_list) == 0:
        return MethodType.INSTANCE_METHOD

    # Traverse in reversed order, because it's possible to
    # stack `@classmethod` on top of `@staticmethod`, and we
    # only want the decorator closest to the method name
    # to count.
    for decorator in node.decorator_list[::-1]:
        if isinstance(decorator, ast.Name):
            if decorator.id == 'classmethod':
                return MethodType.CLASS_METHOD

            if decorator.id == 'staticmethod':
                return MethodType.STATIC_METHOD

    return MethodType.INSTANCE_METHOD


def getDocstring(node: ClassOrFunctionDef) -> str:
    """Get docstring from a class definition or a function definition"""
    docstring_: str | None = ast.get_docstring(node)
    return '' if docstring_ is None else docstring_


def isLastConstructor(
        node: FuncOrAsyncFuncDef,
        parentClass: ast.ClassDef,
) -> bool:
    """
    Return True if the given __init__() is the last constructor in the class.

    Overload stubs typically appear before the real implementation; by
    detecting whether another constructor follows, we can ignore those stubs so
    only the final body gets linted.
    """
    hasSeenNode = False
    for child in parentClass.body:
        if child is node:
            hasSeenNode = True
            continue

        if not hasSeenNode:
            continue

        isConstructor = (
            isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
            and child.name == '__init__'
        )
        if isConstructor:
            return False

    return True


def generateClassMsgPrefix(node: ast.ClassDef, *, appendColon: bool) -> str:
    """
    Generate violation message prefix for classes.

    Parameters
    ----------
    node : ast.ClassDef
        The current node.
    appendColon : bool
        Whether to append a colon (':') at the end of the message prefix

    Returns
    -------
    str
        The violation message prefix
    """
    selfName: str = getNodeName(node)
    colon = ':' if appendColon else ''
    return f'Class `{selfName}`{colon}'


def generateFuncMsgPrefix(
        node: FuncOrAsyncFuncDef,
        parent: ast.AST,
        *,
        appendColon: bool,
) -> str:
    """
    Generate violation message prefix for function def.

    Parameters
    ----------
    node : FuncOrAsyncFuncDef
        The current node.
    parent : ast.AST
        The parent of the current node.
    appendColon : bool
        Whether to append a colon (':') at the end of the message prefix

    Returns
    -------
    str
        The violation message prefix.
    """
    isMethod: bool = isinstance(parent, ast.ClassDef)
    parentName: str = getNodeName(parent)
    selfName: str = getNodeName(node)

    colon = ':' if appendColon else ''

    if isMethod:
        return f'Method `{parentName}.{selfName}`{colon}'

    return f'Function `{selfName}`{colon}'


def getNodeName(node: ast.AST) -> str:
    """Get the name of an AST node"""
    if node is None:
        return ''

    return getattr(node, 'name', '')


@overload
def stripQuotes(string: str) -> str: ...


@overload
def stripQuotes(string: None) -> None: ...


def stripQuotes(string: str | None) -> str | None:
    """
    Strip quotes (both double and single quotes) from the given string. Also,
    strip backticks (`) or double backticks (``) from the beginning and the end
    of the given string.  (Some people use backticks around type hints so that
    they show up more nicely on the HTML documentation page.)
    """
    if string is None:
        return None

    string = stripBacktickWrapper(string)
    return re.sub(r'Literal\[[^\]]+\]|[^L]+', _replacer, string)


def unparseAnnotationWithoutQuotes(node: ast.expr) -> str:
    """
    Unparse a type annotation (or a part of one) into text without quotes, to
    compare with the types in the docstring.

    Parse the annotation first, with its quotes still in place, and then pass
    its nodes here. If the quotes are stripped first, a ``#`` or a ``]`` that
    was inside a string changes how the annotation is parsed.

    What was inside the quotes is formatted like the rest of the annotation, if
    it's valid Python: ``"dict[str,int]"`` becomes ``dict[str, int]``.
    """
    withoutQuotes: str = stripQuotes(unparseName(node))
    try:
        reparsed: ast.AST = ast.parse(withoutQuotes.strip(), mode='eval')
    except (SyntaxError, ValueError):
        # Not valid Python without the quotes, such as `Annotated[int, #x]`
        return withoutQuotes

    return unparseName(reparsed)


def stripBacktickWrapper(string: str) -> str:
    """
    Strip backticks (`) or double backticks (``) that wrap the whole string,
    such as in ``int``. (Some people use backticks around type hints so that
    they show up more nicely on the HTML documentation page.)
    """
    min_length_of_4_backticks: int = 4
    min_length_of_2_backticks: int = 2

    if (
        string.startswith('``')
        and string.endswith('``')
        and len(string) >= min_length_of_4_backticks
    ):
        return string[2:-2]

    if (
        string.startswith('`')
        and string.endswith('`')
        and len(string) >= min_length_of_2_backticks
    ):
        return string[1:-1]

    return string


# With `--check-arg-defaults`, a default value is written after the type hint,
# as in `int, default=3`. This is how docstrings give defaults, and it's also
# how the type hints built from the function signature carry them.
#
# TODO: Recognize other ways of writing a default in docstrings, such as
#  `default: 3`, `default is 3`, `default 3`, and `default=3` without a comma.
#  For now, they are treated as part of the type. See:
#  https://github.com/jsh9/pydoclint/issues/336
_DEFAULT_SEPARATOR_PATTERN = re.compile(r',\s*default\s*=')


def isDefaultOnly(typeHint: str) -> bool:
    """
    Check whether ``typeHint`` has a default value but no type.

    An example is ``, default=3``. An argument like ``value=3``, with a default
    value but no type annotation, gets this from the function signature. Its
    docstring can document it as ``value : , default=3``.
    """
    unwrapped = stripBacktickWrapper(typeHint).lstrip()
    return _DEFAULT_SEPARATOR_PATTERN.match(unwrapped) is not None


def splitOuterDefault(typeHint: str) -> tuple[str, str] | None:
    """
    Split ``typeHint`` into its type and its outer default value: ``int`` and
    ``3`` for ``int, default=3``, or ``''`` and ``3`` for ``, default=3``.
    Backticks that wrap the whole type hint are removed.

    The outer default starts at the first ``, default=`` after an empty or
    valid Python type, so one inside the type itself doesn't count. Return None
    if there is no outer default.

    For example, ``Annotated[int, 'units, default=3']`` has no outer default.
    """
    # Backticks can wrap the type and the default together, such as in
    # ``int, default=3``, so remove them first (just as type comparison does)
    unwrapped = stripBacktickWrapper(typeHint)

    # The outer default starts at the first `, default=` whose preceding text
    # is empty (an untyped arg) or parses (a complete type)
    for match in _DEFAULT_SEPARATOR_PATTERN.finditer(unwrapped):
        typePart = unwrapped[: match.start()].rstrip()
        if not typePart or _isPythonExpression(typePart):
            return typePart, unwrapped[match.end() :].strip()

    return None


def getDefaultValue(typeHint: str) -> str | None:
    """
    Get the outer default value in ``typeHint`` (``3`` in ``int, default=3``),
    or None if there is none.

    Unlike splitOuterDefault(), this also finds the default after a type that
    is not valid Python, which is common in docstrings.

    For example, it is ``None`` in ``list of int, default=None``.
    """
    split = splitOuterDefault(typeHint)
    if split is not None:
        return split[1]

    unwrapped = stripBacktickWrapper(typeHint)
    firstMatch = _DEFAULT_SEPARATOR_PATTERN.search(unwrapped)
    if firstMatch is None or _isPythonExpression(unwrapped):
        # A complete type such as `Annotated[int, 'units, default=3']` only
        # has a `, default=` inside the type, so it has no default value
        return None

    # The type isn't valid Python, so we can't tell where it ends. Assume the
    # default starts at the first `, default=`, because the default value
    # itself can contain `, default=`, as in `default=dict(a=1, default=2)`.
    return unwrapped[firstMatch.end() :].strip()


def defaultValuesEqual(default1: str | None, default2: str | None) -> bool:
    """
    Check whether two default values (as returned by getDefaultValue()) are the
    same. Different ways of writing the same value, such as ``'a'`` and
    ``"a"``, or ``1e-05`` and ``0.00001``, are considered the same, and so are
    two missing default values (None).
    """
    if default1 == default2:
        return True  # a shortcut, which also covers two None values

    if default1 is None or default2 is None:
        return False

    normalized1 = _normalizeExpression(default1)
    normalized2 = _normalizeExpression(default2)
    if normalized1 is not None and normalized2 is not None:
        return normalized1 == normalized2

    return specialEqual(default1.strip(), default2.strip())


def _isPythonExpression(text: str) -> bool:
    try:
        ast.parse(text.strip(), mode='eval')
    except SyntaxError:
        return False

    return True


def _normalizeExpression(text: str) -> str | None:
    try:
        tree = ast.parse(text.strip(), mode='eval')
    except SyntaxError:
        return None

    return unparseName(tree)


def _replacer(match: Match[str]) -> str:
    # If the matched string starts with 'Literal', return it unmodified
    if match.group(0).startswith('Literal'):
        return match.group(0)

    # If the matched string contains ', default=', preserve quotes after it
    if ', default=' in match.group(0):
        return match.group(0)

    # Otherwise, remove all quotes
    return match.group(0).replace('"', '').replace("'", '')


def appendArgsToCheckToV105(
        *,
        original_v105: Violation,
        codeArgs: ArgList,
        docArgs: ArgList,
) -> Violation:
    """Append the arg names to check to the error message of v105 or v605"""
    argsToCheck: list[Arg] = codeArgs.findArgsWithDifferentTypeHints(docArgs)
    argNames: str = ', '.join(_.name for _ in argsToCheck)
    return original_v105.appendMoreMsg(moreMsg=argNames)


def specialEqual(str1: str, str2: str) -> bool:
    """
    Check string equality but treat any single quotes as the same as double
    quotes, and ignore line breaks in either strings, and also ignore any
    in-line comments in either string.
    """
    if str1 == str2:
        return True  # using shortcuts to speed up evaluation

    if '#' in str1:
        str1 = _stripInlineComment(str1)

    if '#' in str2:
        str2 = _stripInlineComment(str2)

    if '\n' in str1 or '\n' in str2:
        str1 = str1.replace(' ', '').replace('\n', '')
        str2 = str2.replace(' ', '').replace('\n', '')

    if len(str1) != len(str2):
        return False  # using shortcuts to speed up evaluation

    quotes = {'"', "'"}
    for char1, char2 in zip(str1, str2, strict=False):
        if char1 == char2:
            continue

        if char1 in quotes and char2 in quotes:
            continue

        return False

    return True


def _stripInlineComment(text: str) -> str:
    """Remove an inline comment without cutting off a quoted hash character."""
    try:
        for token in tokenize.generate_tokens(StringIO(text).readline):
            if token.type == tokenize.COMMENT:
                line, column = token.start
                lines = text.split('\n')
                return (
                    '\n'.join([*lines[: line - 1], lines[line - 1][:column]])
                ).rstrip()
    except (tokenize.TokenError, IndentationError):
        # Docstring type hints need not be complete Python expressions.
        pass

    return text


def doList1ItemsStartWithList2Items(
        list1: list[str],
        list2: list[str],
) -> bool:
    """
    Check whether all the elements in list1 start with the corresponding
    element in list2.
    """
    if len(list1) != len(list2):
        return False

    if list1 == list2:  # short-circuit, maybe faster than explicit for loop
        return True

    for elem1, elem2 in zip(list1, list2, strict=False):
        if not elem1.startswith(elem2):
            return False

    return True


def buildFuncArgToDefaultMapping(
        funcDef: FuncOrAsyncFuncDef,
) -> dict[ast.arg, ast.expr]:
    """
    Build a mapping from AST arguments to their default values using proper AST
    structure.

    Parameters
    ----------
    funcDef : FuncOrAsyncFuncDef
        Function definition node

    Returns
    -------
    dict[ast.arg, ast.expr]
        Dictionary mapping arguments to their default values
    """
    argToDefaultMapping: dict[ast.arg, ast.expr] = {}

    # Positional-only arguments (the ones before `/`) come first, and they
    # share `defaults` with the other positional arguments
    positionalArgs = funcDef.args.posonlyargs + funcDef.args.args
    kwOnlyArgs = funcDef.args.kwonlyargs
    defaults = funcDef.args.defaults
    kwDefaults = funcDef.args.kw_defaults

    # Map positional arguments to their defaults
    # defaults correspond to the LAST len(defaults) positional arguments
    if defaults:
        numArgs = len(positionalArgs)
        numDefaults = len(defaults)
        argsWithDefaultsStart = numArgs - numDefaults

        for i, default in enumerate(defaults):
            argIndex = argsWithDefaultsStart + i
            if argIndex < len(positionalArgs):
                argToDefaultMapping[positionalArgs[argIndex]] = default

    # Map keyword-only arguments to their defaults
    # kwDefaults has one-to-one correspondence with kwOnlyArgs
    argToDefaultMapping.update({
        kwOnlyArg: defaultValue
        for kwOnlyArg, defaultValue in zip(
            kwOnlyArgs,
            kwDefaults,
            strict=False,
        )
        if defaultValue is not None
    })

    return argToDefaultMapping


def buildClassAttrToDefaultMapping(
        classDef: ast.ClassDef,
) -> dict[str, ast.expr]:
    """
    Build a mapping from class attribute names to their default values using
    proper AST structure.

    Parameters
    ----------
    classDef : ast.ClassDef
        Class definition node

    Returns
    -------
    dict[str, ast.expr]
        Dictionary mapping attribute names to their default values
    """
    attrToDefaultMapping: dict[str, ast.expr] = {}

    # Iterate through the class body to find attribute assignments
    for node in classDef.body:
        if isinstance(node, ast.AnnAssign) and isinstance(
            node.target, ast.Name
        ):
            # This is a typed attribute assignment like: attr: int = 42
            if node.value is not None:
                attrToDefaultMapping[node.target.id] = node.value
        elif isinstance(node, ast.Assign):
            # This is a regular assignment like: attr = 42
            for target in node.targets:
                if isinstance(target, ast.Name):
                    attrToDefaultMapping[target.id] = node.value

    return attrToDefaultMapping


def isPlaceholderDefault(default: ast.expr) -> bool:
    """
    Return whether ``default`` is the ``...`` placeholder.

    In stub (.pyi) files, ``= ...`` means that there is a default value but
    doesn't say what it is. Only the literal ``...`` counts; the name
    ``Ellipsis`` doesn't.
    """
    return isinstance(default, ast.Constant) and default.value is Ellipsis


def stripCommentsFromTypeHints(typeHint: str) -> str:
    """
    Strip comments from type hints to enable comparison between docstring type
    hints and actual type hints.
    """
    result: str
    try:
        parsed = unparseName(ast.parse(typeHint))
        result = parsed if parsed is not None else typeHint
    except SyntaxError:
        result = typeHint

    return result


class NameKind(Enum):
    """Mutually exclusive categories for Python names."""

    PUBLIC = auto()  # value, value_
    PRIVATE = auto()  # _value, __value, _value__
    UNDERSCORE_ONLY = auto()  # _, __, ___
    SPECIAL_DUNDER = auto()  # __value__, __slots__, ___value___


def classifyName(name: str) -> NameKind:
    """Classify a Python name by its leading and trailing underscores."""
    underscoreOnly = bool(name) and set(name) == {'_'}
    if underscoreOnly:
        return NameKind.UNDERSCORE_ONLY

    if name.startswith('__') and name.endswith('__'):
        return NameKind.SPECIAL_DUNDER

    if name.startswith('_'):
        return NameKind.PRIVATE

    return NameKind.PUBLIC


def isPrivateName(name: str) -> bool:
    """
    Return True if ``name`` is considered private.

    A variable is considered private if its name starts with an underscore,
    contains at least one non-underscore character, and is not a special
    double-leading-and-trailing-underscore name.

    Parameters
    ----------
    name : str
        A variable name

    Returns
    -------
    bool
        True if ``name`` is private, else False.
    """
    return classifyName(name) is NameKind.PRIVATE


def isUnderscoreOnlyName(name: str) -> bool:
    """Return whether ``name`` consists only of underscore characters."""
    return classifyName(name) is NameKind.UNDERSCORE_ONLY


PYTHON_FILE_PATTERN = '*.py'
STUB_FILE_PATTERN = '*.pyi'


def isStubFilename(filename: str | Path) -> bool:
    """
    Return whether ``filename`` is a stub (.pyi) file.

    This follows the same case rules as ``rglob()`` in folder scans in
    ``main.py`` (the platform's rules): on Windows, ``API.PYI`` is a stub file
    too.
    """
    return Path(filename).match(STUB_FILE_PATTERN)
