# Notes on `Generator` vs `Iterator`

<!--TOC-->

______________________________________________________________________

**Table of Contents**

- [1. Functions that both yield and return](#1-functions-that-both-yield-and-return)
- [2. Which return annotations count as generators or iterators](#2-which-return-annotations-count-as-generators-or-iterators)

______________________________________________________________________

<!--TOC-->

## 1. Functions that both yield and return

Most likely, you landed on this page because you saw a `DOC405` violation:

> DOC405: Method `myMethod` has both "return" and "yield" statements. Please
> use Generator[YieldType, SendType, ReturnType] as the return type annotation,
> and put your yield type in YieldType and return type in ReturnType.

If you are trying to write functions that both yield and return something, such
as this one:

```python
from typing import Generator

def echo_round() -> Generator[int, float, str]:
    sent = yield 0
    while sent >= 0:
        sent = yield round(sent)  # round() returns int
    return 'Done'
```

the most appropriate return type annotation would be a `Generator`.

According to Python's official documentation
(https://docs.python.org/3/library/typing.html#typing.Generator), the three
components of a `Generator` type annotation are:

- Yield type
- Send type
- Return type

Therefore, the recommended way to specify the return type annotation is like
what the example above shows. And the recommended way to write the docstring is
to use both a "Yields" section and a "Return" section to document the yield and
return values/types.

## 2. Which return annotations count as generators or iterators

Some checks depend on whether the return annotation is a generator or an
iterator: whether a "Returns" section is needed (`DOC201`), whether a "Yields"
section is allowed (`DOC403`), and which type the "Yields" section should have
(`DOC404`). _pydoclint_ decides this by the name of the return annotation,
which has to be exactly `Generator`, `AsyncGenerator`, `Iterator`, `Iterable`,
`AsyncIterator`, or `AsyncIterable`, written as a bare name, with or without
`[...]`. (This is the rule for
[all names with a special meaning](https://jsh9.github.io/pydoclint/notes_for_users.html#11-names-with-a-special-meaning-must-be-written-as-bare-names).)

So `Iterator[int]` and `Iterator` are recognized, after
`from typing import Iterator` or `from collections.abc import Iterator`.

These are not recognized:

- Qualified names, such as `typing.Iterator[int]` (after `import typing`),
  `collections.abc.Iterator[int]` (after `import collections.abc`), or
  `t.Iterator[int]` (after `import typing as t`). Import the name directly and
  write `Iterator[int]` instead.
- Renamed imports, such as `It[int]` after `from typing import Iterator as It`
- Unions and `Optional`, such as `Iterator[int] | None` or
  `Optional[Iterator[int]]`. A function with "yield" statements always returns
  a generator object and never `None`, so leave out the `None` part.
- Other wrapped annotations, such as `Annotated[Iterator[int], ...]`
- Quoted annotations (forward references), such as `"Iterator[int]"`
- Names that only start with one of the six names, such as `IterableDataset`

A return annotation that isn't recognized is treated like any other return
type. For a function that yields, this means `DOC201` and `DOC203` (as if it
needed a "Returns" section), and `DOC403` and `DOC404` (as if it couldn't have
a "Yields" section), or `DOC405` if it also has "return" statements.

If the function yields and the return annotation is a qualified name that ends
with one of the six names, _pydoclint_ also checks what would happen with the
bare name. The violations that the bare name would fix end with a note like
this one:

> (Note: pydoclint only recognizes the bare name `Iterator`, not
> `typing.Iterator`. If this is the `Iterator` from `typing` or
> `collections.abc`, please import it using "from collections.abc import
> Iterator" and write `Iterator` instead.)

In stub files and abstract methods, a "Yields" section is enough to show that
the function yields, unless its body has a "return" statement. If a function
yields and also returns a value, only a qualified `Generator` gets the note,
because `Iterator` would be wrong there too.

The note says "if", because _pydoclint_ doesn't resolve imports. A class from
another library that happens to have one of the six names, such as
`numpy.random.Generator`, is treated like any other return type when it is
written as `np.random.Generator` or `numpy.random.Generator`. When it is
imported directly and written as `Generator`, it is treated like
`typing.Generator`, and a missing "Returns" section may then go unreported.
