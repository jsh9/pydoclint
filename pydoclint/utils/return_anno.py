from __future__ import annotations

import ast
import json

from pydoclint.utils.generic import (
    stripBacktickWrapper,
    stripQuotes,
    unparseAnnotationWithoutQuotes,
)


def _parseAnnotationExpr(text: str) -> ast.expr | None:
    """
    Parse the text of an annotation, with its quotes still in place. If the
    whole annotation is a forward reference (such as ``'tuple[int, str]'``),
    parse what's inside the quotes. Return None if the text can't be parsed.
    """
    try:
        expr: ast.expr = ast.parse(text.strip(), mode='eval').body
        if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
            expr = ast.parse(expr.value.strip(), mode='eval').body
    except (SyntaxError, ValueError):
        # ValueError: null bytes in the text, in Python 3.11 and older
        return None

    return expr


class ReturnAnnotation:
    """
    A class to hold the return annotation in a function's signature.

    Use ``annotation`` (which has no quotes) to compare with the types in the
    docstring, and ``rawAnnotation`` (which still has its quotes) to parse the
    annotation: without the quotes, a ``#`` or a ``]`` that was inside a string
    changes how the annotation is parsed.

    Parameters
    ----------
    annotation : str | None
        The return annotation. ``None`` means that there is no return
        annotation.
    rawAnnotation : str | None, default=None
        The return annotation with its quotes still in place. Pass it only if
        ``annotation`` has already lost its quotes; by default it is
        ``annotation``.
    """

    def __init__(
            self,
            annotation: str | None,
            *,
            rawAnnotation: str | None = None,
    ) -> None:
        self.annotation: str | None = stripQuotes(annotation)
        self.rawAnnotation: str | None = (
            annotation if rawAnnotation is None else rawAnnotation
        )

    def __str__(self) -> str:
        return f'ReturnAnnotation(annotation={json.dumps(self.annotation)})'

    def __repr__(self) -> str:
        return self.__str__()

    def decompose(self) -> list[str]:
        """
        Numpy style allows decomposing the returning tuple into individual
        element.  For example, if the return annotation is ``Tuple[int,
        bool]``, you can put 2 return values in the return section: int, and
        bool.

        This method decomposes such return annotation into individual elements.

        Returns
        -------
        list[str]
            The decomposed element
        """
        tupleSubscript: ast.Subscript | None = self._parseTupleSubscript()
        if tupleSubscript is None:
            return self.putAnnotationInList()

        sliceExpr: ast.expr = tupleSubscript.slice
        elts: list[ast.expr] = (
            sliceExpr.elts if isinstance(sliceExpr, ast.Tuple) else [sliceExpr]
        )
        if (
            len(elts) > 0
            and isinstance(elts[-1], ast.Constant)
            and elts[-1].value is Ellipsis
        ):
            # Such as `Tuple[int, ...]`: we don't know the tuple's length
            return self.putAnnotationInList()

        return [unparseAnnotationWithoutQuotes(_) for _ in elts]

    def _isTuple(self) -> bool:
        return self._parseTupleSubscript() is not None

    def _parseTupleSubscript(self) -> ast.Subscript | None:
        if self.rawAnnotation is None:
            return None

        expr: ast.expr | None = _parseAnnotationExpr(
            stripBacktickWrapper(self.rawAnnotation)
        )
        if not isinstance(expr, ast.Subscript):
            return None

        subscriptHead: ast.expr = expr.value
        if isinstance(subscriptHead, ast.Name):
            headName: str | None = subscriptHead.id
        elif isinstance(subscriptHead, ast.Constant) and isinstance(
            subscriptHead.value, str
        ):
            # Handles stringified head such as `'tuple'[int, int, str]`
            headName = subscriptHead.value
        else:
            headName = None

        # Only top-level tuple/Tuple annotations are decomposed here.
        return expr if headName in {'tuple', 'Tuple'} else None

    def putAnnotationInList(self) -> list[str]:
        """Put annotation string in a list"""
        return [] if self.annotation is None else [self.annotation]
