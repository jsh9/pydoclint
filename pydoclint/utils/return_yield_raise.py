from __future__ import annotations

import ast
import copy
from enum import Enum, auto
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Generator

from pydoclint.utils import walk
from pydoclint.utils.ast_types import BlockType, FuncOrAsyncFuncDef
from pydoclint.utils.unparser_custom import unparseName

ReturnType = type[ast.Return]
ExprType = type[ast.expr]
YieldAndYieldFromTypes = tuple[type[ast.Yield], type[ast.YieldFrom]]
FuncOrAsyncFuncTypes = tuple[type[ast.FunctionDef], type[ast.AsyncFunctionDef]]
FuncOrAsyncFunc = (ast.FunctionDef, ast.AsyncFunctionDef)

# The return annotations that make a function a generator or an iterator. They
# are only recognized as bare names (`Iterator`, not `typing.Iterator`).
GENERATOR_NAMES: frozenset[str] = frozenset({'Generator', 'AsyncGenerator'})
ITERATOR_NAMES: frozenset[str] = frozenset({
    'Iterator',
    'Iterable',
    'AsyncIterator',
    'AsyncIterable',
})


class GeneratorAnnotationKind(Enum):
    """Supported generator-like return annotation kinds."""

    GENERATOR = auto()
    ASYNC_GENERATOR = auto()


def hasReturnAnnotation(node: FuncOrAsyncFuncDef) -> bool:
    """Check whether the function node has a return type annotation"""
    return node.returns is not None


def isReturnAnnotationNone(node: FuncOrAsyncFuncDef) -> bool:
    """Check whether the return type annotation if ``None``"""
    return _isNone(node.returns)


def _isNone(node: ast.expr | None) -> bool:
    return isinstance(node, ast.Constant) and node.value is None


def isReturnAnnotationNoReturn(node: FuncOrAsyncFuncDef) -> bool:
    """Check whether the return type annotation if ``NoReturn``"""
    if node.returns is None:
        return False

    returnAnnotation: str | None = unparseName(node.returns)
    return returnAnnotation == 'NoReturn'


def hasGeneratorAsReturnAnnotation(node: FuncOrAsyncFuncDef) -> bool:
    """Check whether the function node has a 'Generator' return annotation"""
    return getGeneratorAnnotationKind(node) is not None


def getGeneratorAnnotationKind(
        node: FuncOrAsyncFuncDef,
) -> GeneratorAnnotationKind | None:
    """Return the generator-like annotation kind for ``node`` if present."""
    returnAnno = _getReturnAnnotationName(node)
    if returnAnno == 'AsyncGenerator':
        return GeneratorAnnotationKind.ASYNC_GENERATOR

    if returnAnno == 'Generator':
        return GeneratorAnnotationKind.GENERATOR

    return None


def hasIteratorOrIterableAsReturnAnnotation(node: FuncOrAsyncFuncDef) -> bool:
    """
    Check whether ``node`` has a 'Iterator' or 'Iterable' return annotation
    """
    return _getReturnAnnotationName(node) in ITERATOR_NAMES


def _getReturnAnnotationName(node: FuncOrAsyncFuncDef) -> str | None:
    """
    Get the name of a return annotation that is a bare name, with or without a
    subscript (such as ``Iterator`` or ``Iterator[int]``).

    Every other annotation gives None: a qualified name (such as
    ``typing.Iterator[int]``), a union, a string forward reference, and so on.
    Imports are not resolved.
    """
    annotation = node.returns
    if isinstance(annotation, ast.Subscript):
        annotation = annotation.value

    if isinstance(annotation, ast.Name):
        return annotation.id

    return None


def getQualifiedGeneratorOrIteratorName(
        node: FuncOrAsyncFuncDef,
) -> str | None:
    """
    Get the name in the return annotation if it is a qualified (dotted) name
    that ends with a generator or iterator name, such as ``typing.Iterator`` in
    ``typing.Iterator[int]``. Otherwise, return None.

    Such an annotation is not recognized as a generator or an iterator. This
    function only finds it, so that violations can ask for the bare name.
    Imports are not resolved, so ``np.random.Generator`` is found too.
    """
    annotation = node.returns
    if isinstance(annotation, ast.Subscript):
        annotation = annotation.value

    if not isinstance(annotation, ast.Attribute):
        return None

    if annotation.attr not in GENERATOR_NAMES | ITERATOR_NAMES:
        return None

    root: ast.expr = annotation
    while isinstance(root, ast.Attribute):
        root = root.value

    if isinstance(root, ast.Name):
        return unparseName(annotation)

    return None


def replaceReturnAnnotationName(
        node: FuncOrAsyncFuncDef,
        newName: str,
) -> FuncOrAsyncFuncDef:
    """
    Copy ``node`` with another name in its return annotation, and keep the
    subscript: with ``Iterator`` as the new name, ``typing.Iterator[int]``
    becomes ``Iterator[int]``. ``node`` itself doesn't change.
    """
    newAnnotation: ast.expr = ast.Name(id=newName, ctx=ast.Load())
    if isinstance(node.returns, ast.Subscript):
        newAnnotation = ast.Subscript(
            value=newAnnotation,
            slice=node.returns.slice,
            ctx=ast.Load(),
        )

    newNode = copy.copy(node)
    newNode.returns = newAnnotation
    return newNode


def hasYieldStatements(node: FuncOrAsyncFuncDef) -> bool:
    """Check whether the function node has any yield statements"""

    def isThisNodeAYieldStmt(node_: ast.AST) -> bool:
        return isinstance(node_, ast.Expr) and isinstance(
            node_.value, (ast.Yield, ast.YieldFrom)
        )

    return _hasExpectedStatements(node, isThisNodeAYieldStmt)


def hasReturnStatements(node: FuncOrAsyncFuncDef) -> bool:
    """Check whether the function node has any return statements"""

    def isThisNodeAReturnStmt(node_: ast.AST) -> bool:
        return isinstance(node_, ast.Return)

    return _hasExpectedStatements(node, isThisNodeAReturnStmt)


def hasBareReturnStatements(node: FuncOrAsyncFuncDef) -> bool:
    """
    Check whether the function node has bare return statements (i.e., just a
    "return" without anything behind it)
    """

    def isThisNodeABareReturnStmt(node_: ast.AST) -> bool:
        return isinstance(node_, ast.Return) and node_.value is None

    return _hasExpectedStatements(node, isThisNodeABareReturnStmt)


def hasReturnStatementsWithValue(node: FuncOrAsyncFuncDef) -> bool:
    """
    Check whether the function node has return statements with something behind
    the "return" (including "return None")
    """

    def isThisNodeAReturnStmtWithValue(node_: ast.AST) -> bool:
        return isinstance(node_, ast.Return) and node_.value is not None

    return _hasExpectedStatements(node, isThisNodeAReturnStmtWithValue)


def hasRaiseStatements(node: FuncOrAsyncFuncDef) -> bool:
    """Check whether the function node has any raise statements"""

    def isThisNodeARaiseStmt(node_: ast.AST) -> bool:
        return isinstance(node_, ast.Raise)

    return _hasExpectedStatements(node, isThisNodeARaiseStmt)


def hasAssertStatements(node: FuncOrAsyncFuncDef) -> bool:
    """Check whether the function node has any assert statements"""

    def isThisNodeAnAssertStmt(node_: ast.AST) -> bool:
        return isinstance(node_, ast.Assert)

    return _hasExpectedStatements(node, isThisNodeAnAssertStmt)


def getRaisedExceptions(
        node: FuncOrAsyncFuncDef,
        shouldDeclareAssertError: bool = False,  # noqa: FBT001, FBT002
) -> list[str]:
    """Get the raised exceptions in a function node as a sorted list"""
    return sorted(set(_getRaisedExceptions(node, shouldDeclareAssertError)))


def _getRaisedExceptions(
        node: FuncOrAsyncFuncDef,
        shouldDeclareAssertError: bool = False,  # noqa: FBT001, FBT002
) -> Generator[str, None, None]:
    """Yield the raised exceptions or asserts in a function node"""
    childLineNum: int = -999

    # key: child lineno, value: (parent lineno, is parent a function?)
    familyTree: dict[int, tuple[int, bool]] = {}

    currentParentExceptHandler: ast.ExceptHandler | None = None

    exceptionName: str | None

    # Depth-first guarantees the last-seen exception handler
    # is a parent of child.
    for child, parent in walk.walk_dfs(node):
        childLineNum = _updateFamilyTree(child, parent, familyTree)

        if isinstance(child, ast.Assert) and shouldDeclareAssertError:
            yield 'AssertionError (implicitly from the `assert` statement)'

        if isinstance(parent, ast.ExceptHandler):
            currentParentExceptHandler = parent

        if (
            isinstance(child, ast.Raise)
            and isinstance(
                parent,
                (ast.AsyncFunctionDef, ast.FunctionDef, BlockType),
            )
            and _confirmThisStmtIsNotWithinNestedFunc(
                foundStatementTemp=True,
                familyTree=familyTree,
                lineNumOfStatement=childLineNum,
                lineNumOfThisNode=node.lineno,
            )
        ):
            for subnode, _ in walk.walk_dfs(child):
                if isinstance(subnode, ast.Name):
                    if isinstance(child.exc, ast.Attribute):
                        # case: looks like m.n.exception
                        exceptionName = unparseName(child.exc)
                        assert isinstance(exceptionName, str)
                        yield exceptionName
                    elif isinstance(child.exc, ast.Call) and isinstance(
                        child.exc.func, ast.Attribute
                    ):
                        # case: looks like m.n.exception()
                        exceptionName = unparseName(child.exc.func)
                        assert isinstance(exceptionName, str)
                        yield exceptionName
                    elif (
                        currentParentExceptHandler
                        and currentParentExceptHandler.name
                        and subnode.id == currentParentExceptHandler.name
                    ):
                        # case: "except <> as e; raise e" -> we must yield the
                        # stuff in <>
                        #
                        # Note:
                        # if subnode.id != currentParentExceptHandler.name,
                        # the user is raising something not bound by
                        # this exception handler (meaning we should fall
                        # through to yielding the subnode.id)
                        yield from _extractExceptionsFromExcept(
                            currentParentExceptHandler
                        )
                    else:
                        yield subnode.id

                    break
            else:
                # if "raise" statement was alone, it must be inside an "except"
                if currentParentExceptHandler:
                    yield from _extractExceptionsFromExcept(
                        currentParentExceptHandler,
                    )


def _extractExceptionsFromExcept(
        node: ast.ExceptHandler,
) -> Generator[str, None, None]:
    if isinstance(node.type, ast.Name):
        yield node.type.id

    exceptionName: str | None

    if isinstance(node.type, ast.Attribute):
        # case: looks like m.n.exception
        exceptionName = unparseName(node.type)
        assert isinstance(exceptionName, str)
        yield exceptionName

    if isinstance(node.type, ast.Tuple):
        for elt in node.type.elts:
            if isinstance(elt, ast.Attribute):
                # case: looks like m.n.exception
                exceptionName = unparseName(elt)
                assert isinstance(exceptionName, str)
                yield exceptionName
            elif isinstance(elt, ast.Name):
                yield elt.id


def _hasExpectedStatements(
        node: FuncOrAsyncFuncDef,
        isThisNodeAnExpectedStmt: Callable[[ast.AST], bool],
) -> bool:
    """
    Check whether the node contains an expected statement (return, yield,
    raise, or assert).
    """
    childLineNum: int = -999
    foundExpectedStmt: bool = False

    # key: child lineno, value: (parent lineno, is parent a function?)
    familyTree: dict[int, tuple[int, bool]] = {}

    for child, parent in walk.walk(node):
        childLineNum = _updateFamilyTree(child, parent, familyTree)

        if isThisNodeAnExpectedStmt(child):
            if isinstance(parent, (ast.AsyncFunctionDef, ast.FunctionDef)):
                foundExpectedStmt = True
                break

            if isinstance(parent, BlockType):
                foundExpectedStmt = True
                break

    return _confirmThisStmtIsNotWithinNestedFunc(
        foundStatementTemp=foundExpectedStmt,
        familyTree=familyTree,
        lineNumOfStatement=childLineNum,
        lineNumOfThisNode=node.lineno,
    )


def _updateFamilyTree(
        child: ast.AST,
        parent: ast.AST,
        familyTree: dict[int, tuple[int, bool]],
) -> int:
    """
    Structure of ``familyTree``: Key: line number of child node; Value: (line
    number of parent node, whether this parent is a function)
    """
    childLine = _getLineNum(child)
    parentLine = _getLineNum(parent)
    if childLine != -1 and parentLine != -1 and childLine != parentLine:  # noqa: PLR1714
        isFunction = isinstance(parent, FuncOrAsyncFunc)
        familyTree[childLine] = (parentLine, isFunction)

    return childLine


def _getLineNum(node: ast.AST) -> int:
    lineNum = getattr(node, 'lineno', None)
    if isinstance(lineNum, int):
        return lineNum

    # A ``match`` case stores its source location on the pattern.
    pattern = getattr(node, 'pattern', None)
    patternLineNum = getattr(pattern, 'lineno', None)
    if isinstance(patternLineNum, int):
        return patternLineNum

    return -1


def _confirmThisStmtIsNotWithinNestedFunc(
        foundStatementTemp: bool,  # noqa: FBT001
        familyTree: dict[int, tuple[int, bool]],
        lineNumOfStatement: int,
        lineNumOfThisNode: int,
) -> bool:
    """
    Check whether we REALLY found the expected statement (return, yield, raise,
    or assert).

    Returns True if this statement is not within a nested function of ``node``.
    Returns False if otherwise.

    We do this by checking whether the line number of the parent function of
    the statement is the same as the line number of the node.
    """
    if not foundStatementTemp:
        return False

    parentFuncLineNum = _lookupParentFunc(familyTree, lineNumOfStatement)
    return parentFuncLineNum == lineNumOfThisNode


def _lookupParentFunc(
        familyLine: dict[int, tuple[int, bool]],
        lineNumOfChildNode: int,
) -> int:
    """
    Look up the parent function of the given child node.

    Recursion is used in this function, because the key-val pairs in
    ``familyLine`` only records immediate child-parent mapping.
    """
    if lineNumOfChildNode not in familyLine:
        return -999

    parentLineNum, isParentAFunction = familyLine[lineNumOfChildNode]

    if isParentAFunction:
        return parentLineNum

    return _lookupParentFunc(familyLine, parentLineNum)
