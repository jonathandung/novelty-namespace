# Copyright (c) 2026 Jonathan Dung
# All rights reserved.
"""Create self-contained namespaces with inheritance support."""

from sys import modules

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any, Never, TypeIs, overload

    from ty_extensions import Not

    @overload
    def assert_namespace(o: Namespace) -> Never: ...

    @overload
    def assert_namespace(o: Not[Namespace]) -> Never: ...
else:

    def assert_namespace(o):
        """Ensure that an object is a namespace.

        Raises:
          TypeError: otherwise.

        """
        if not is_namespace(o):
            raise TypeError("expected namespace, got " + type(o).__name__)


__all__ = (
    "FrozenModuleMeta",
    "FrozenNamespaceError",
    "FrozenNamespaceMeta",
    "ModuleMeta",
    "Namespace",
    "NamespaceMeta",
    "NamespaceMetaBase",
    "assert_namespace",
    "get_dict",
    "get_name",
    "get_parents",
    "is_frozen",
    "is_module",
    "is_namespace",
    "replace",
)
_: dict[
    int, tuple[str, tuple[Namespace, ...], dict[str, Any] | frozendict[str, Any]]
] = {}
"""A mapping from memory address of namespaces to their attributes and metadata."""

__version__ = "1.0.0"


class FrozenNamespaceError(AttributeError):
    """Raised when an attempt is made to modify an attribute on a frozen namespace."""


class Namespace:
    """The type of all namespaces or submodules created by this module.

    .. note::
      When using class syntax to subclass a namespace, do not specify any metaclass;
      otherwise, you will get a :class:`TypeError`.
    """

    def __init__(self, *a):
        """Initialize the namespace. Private; should never be called."""
        _[id(self)] = a

    def __getattribute__(self, n, /):
        r = _[id(self)]
        try:
            return r[2][n]
        except KeyError:
            ...
        for c in r[1]:
            try:
                return getattr(c, n)
            except AttributeError:
                ...
        raise AttributeError(n)

    def __repr__(self):
        n = _[id(self)][0]
        return f"<{type(self).__name__} {n}>"

    def __del__(self):
        if _ is not None:  # ty: ignore[redundant-condition-strict]
            _.pop(id(self), None)


class frozenns(Namespace):
    def __setattr__(*_):
        raise FrozenNamespaceError

    __delattr__ = __setattr__


class namespace(Namespace):
    def __setattr__(self, n, v, /):
        _[id(self)][2][n] = v  # ty: ignore[invalid-assignment]

    def __delattr__(self, n, /):
        del _[id(self)][2][n]  # ty: ignore[not-subscriptable]

    __hash__ = None


class a(Namespace):
    def __init__(self, *a, _=modules):
        """Initialize the module."""
        super().__init__(*a)
        _[a[0]] = self  # ty: ignore[invalid-assignment]


class frozenmod(a, frozenns): ...


class module(a, namespace): ...


def r(n):

    def _(c, m="cannot subclass " + n, /, **k):  # ruff: ignore[unused-function-parameter]
        raise TypeError(m)

    return classmethod(_)


def u(a, b, c, _=__import__("itertools").chain, /):
    return a | b if isinstance(a, c) else c(_(a.items(), b.items()))


class NamespaceMetaBase(type):
    """Base class for metaclasses used to create namespaces."""

    def __init_subclass__(cls, r=r, f=__import__("types").resolve_bases, u=u, /, *, t):
        def z(_, n, b, a, /, **k):
            return t(
                n
                if (m := a.get("__module__")) is None or m == "__main__"
                else f"{m}.{n}",
                f(b),
                a | k if t.__hash__ is None else u(a, k, frozendict),
            )

        cls.__new__, cls.__init_subclass__ = z, r(cls.__name__)


class NamespaceMeta(NamespaceMetaBase, t=namespace):
    """Choose this metaclass to create a namespace using class syntax."""


class FrozenNamespaceMeta(NamespaceMetaBase, t=frozenns):
    """Choose this metaclass to create a frozen namespace using class syntax.

    Attributes on frozen namespaces are immutable. Attempting to set or delete any
    attribute will raise :exc:`FrozenNamespaceError`.
    """


class ModuleMeta(NamespaceMetaBase, t=module):
    """Choose this metaclass to create a submodule using class syntax.

    The submodule lives under the current module and can be imported as such, unless
    created in the ``__main__`` module, in which case it is considered top-level.
    """


class FrozenModuleMeta(NamespaceMetaBase, t=frozenmod):
    """Choose this metaclass to create a frozen submodule using class syntax.

    Attributes on frozen submodules are immutable. Attempting to set or delete any
    attribute will raise :exc:`FrozenNamespaceError`.
    """


def is_namespace(o: object) -> TypeIs[Namespace]:
    """Self-explanatory.

    Returns:
      Whether the object passed is a namespace.

    Raises:
      RuntimeError:
        if the object is a dangling namespace; that is, an instance of the namespace
        class which is not found in the internal namespace registry.

    """
    if not isinstance(o, Namespace):
        return False
    if id(o) in _:
        return True
    m = "dangling namespace"
    raise RuntimeError(m)


def is_frozen(ns: Namespace) -> bool:
    """Self-explanatory.

    Returns:
      Whether the namespace passed is frozen.

    """
    assert_namespace(ns)
    return object.__getattribute__(ns, "__hash__") is not None  # ruff: ignore[unnecessary-dunder-call]


def is_module(ns: Namespace, _=modules.get) -> bool:
    """Self-explanatory.

    Returns:
      Whether the namespace passed is a module.

    """
    return _(get_name(ns)) is ns


def get_dict(
    ns: Namespace, *, writethrough: bool = False
) -> dict[str, Any] | frozendict[str, Any]:
    """Give a dictionary representing the members of the namespace.

    Args:
      ns: The namespace to get the dictionary from.
      writethrough:
        ``False`` by default. If ``True``, the returned dictionary will be a reference
        to the internal dictionary of the namespace; otherwise, a copy of the internal
        dictionary will be returned.

    Returns:
      A possibly frozen dictionary containing the members of the namespace.

    Raises:
      FrozenNamespaceError:
        When ``writethrough=True`` is specified and ``ns`` is a frozen namespace, the
        attributes of which cannot be written to by design.

    """
    f, d = is_frozen(ns), _[id(ns)][2]
    if f:
        if writethrough:
            raise FrozenNamespaceError
    elif not writethrough:
        return d.copy()
    return d


def get_name(ns: Namespace, *, qualified: bool = True) -> str:
    """Return the name of the namespace passed.

    Args:
      ns: The namespace to get the name of.
      qualified:
        Whether to return the qualified name (i.e. including the module where it was
        defined); ``True`` by default.

    Returns:
      The name as a string.

    """
    assert_namespace(ns)
    n = _[id(ns)][0]
    return n if qualified else n.rpartition(".")[-1]


def get_parents(ns: Namespace) -> tuple[Namespace, ...]:
    """Return the namespaces from which the namespace derives using subclass syntax.

    This means the child namespace inherits all attributes and functions bound to the
    parent namespaces.

    Args:
      ns: The namespace to get the parents of.

    Returns:
      A tuple of parents.

    """
    assert_namespace(ns)
    return _[id(ns)][1]


def replace(
    ns: Namespace,
    meta: type[NamespaceMetaBase] | None = None,
    name: str | None = None,
    bases: tuple[Namespace, ...] | None = None,
    attrs: dict[str, Any] | frozendict[str, Any] | None = None,
    _m=frozendict(
        {
            namespace: NamespaceMeta,
            frozenns: FrozenNamespaceMeta,
            module: ModuleMeta,
            frozenmod: FrozenModuleMeta,
        }
    ),
    _u=u,
    _d=type(  # ruff: ignore[function-call-in-parameter-default]
        "",
        (),
        {
            "__repr__": lambda _, /: "sys.modules",
            "__contains__": modules.__contains__,
            "__setitem__": modules.__setitem__,
        },
    )(),
):
    """Return a new namespace with the same attributes, bases and name unless replaced.

    The semantics of this function are similar to those of :func:`copy.replace`, hence
    the name. The original namespace is not modified in any case.

    Args:
      ns: The namespace to copy.
      meta:
        The namespace metaclass to use to create the copy. If ``None`` or not passed,
        the original type is retained.
      name:
        The name of the copy. If ``None`` or not passed, the original name is retained.
      bases:
        The parents of the copy. If ``None`` or not passed, the original parents are
        retained.
      attrs:
        A dictionary of attributes to update the original attributes with. If ``None``
        or not passed, no update is done.

    Returns:
      The new namespace.

    Raises:
      KeyError:
        if the metaclass is a module and a module with the target name is already
        present in :data:`sys.modules`.

    """
    e = _[id(ns)]
    if meta is None:
        meta = _m[type(ns)]  # ty: ignore[invalid-argument-type, unsound-assignment]
    n = meta.__name__
    c = frozendict if n.startswith("Frozen") else dict
    if name is None:
        name = e[0]
    r = meta(
        name.rpartition(".")[-1],
        e[1] if bases is None else bases,  # ty: ignore[invalid-argument-type]
        c(e[2]) if attrs is None else _u(e[2], attrs, c),
    )
    if "Module" in n:
        if name in _d:
            m = "name not passed or conflicts with an existing module"
            raise KeyError(m)
        _d[name] = r  # ty: ignore[invalid-assignment]
    return r


del TYPE_CHECKING, modules, frozenmod, frozenns, a, r, u, module, namespace
