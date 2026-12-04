# ruff: file-ignore[undocumented-public-method, useless-expression]
"""Tests for novelty_namespace."""

import sys
import unittest as u

import novelty_namespace as m


class TestSubclassProhibited(u.TestCase):
    def test_cannot_subclass_meta(self):
        with self.assertRaises(TypeError):

            class Meta(m.NamespaceMeta): ...


class TestNamespaceBasics(u.TestCase):
    def test_create_namespace_via_metaclass(self):
        class NS(metaclass=m.NamespaceMeta):
            x = 1
            y = 2

        self.assertIsInstance(NS, m.Namespace)
        self.assertEqual(NS.x, 1)
        self.assertEqual(NS.y, 2)

    def test_repr(self):
        class NS(metaclass=m.NamespaceMeta): ...

        self.assertIn("NS", repr(NS))
        self.assertTrue(repr(NS).startswith("<"))
        self.assertTrue(repr(NS).endswith(">"))

    def test_attribute_errors(self):
        class NS(metaclass=m.NamespaceMeta):
            a = 1

        with self.assertRaises(AttributeError):
            NS.nonexistent
        with self.assertRaises(AttributeError):
            NS.also_missing

    def test_direct_instantiation_is_private(self):
        ns = m.Namespace("name", (), {"a": 1})
        self.assertEqual(ns.a, 1)


class TestNamespaceMutation(u.TestCase):
    def test_namespace_attributes_are_writable(self):
        class NS(metaclass=m.NamespaceMeta):
            a = 1

        NS.a = 2
        self.assertEqual(NS.a, 2)
        NS.b = 3
        self.assertEqual(NS.b, 3)
        del NS.b
        with self.assertRaises(AttributeError):
            NS.b

    def test_namespace_is_unhashable(self):
        class NS(metaclass=m.NamespaceMeta): ...

        with self.assertRaises(TypeError):
            hash(NS)


class TestInheritance(u.TestCase):
    def test_bases_are_consulted(self):
        class Base(metaclass=m.NamespaceMeta):
            inherited = "yes"

        class Derived(Base):
            own = "here"

        self.assertEqual(Derived.own, "here")
        self.assertEqual(Derived.inherited, "yes")

    def test_instance_dict_shadows_base(self):
        class Base(metaclass=m.NamespaceMeta):
            val = "base"

        class Derived(Base):
            val = "derived"

        self.assertEqual(Derived.val, "derived")

    def test_multiple_inheritance_lookup_order(self):
        class A(metaclass=m.NamespaceMeta):
            name = "A"

        class B(metaclass=m.NamespaceMeta):
            name = "B"

        class C(A, B): ...

        self.assertEqual(C.name, "A")


class TestFrozenNamespace(u.TestCase):
    def test_frozen_attributes_readable(self):
        class F(metaclass=m.FrozenNamespaceMeta):
            a = 1

        self.assertEqual(F.a, 1)

    def test_frozen_setattr_raises(self):
        class F(metaclass=m.FrozenNamespaceMeta):
            a = 1

        with self.assertRaises(m.FrozenNamespaceError):
            F.a = 2

    def test_frozen_delattr_raises(self):
        class F(metaclass=m.FrozenNamespaceMeta):
            a = 1

        with self.assertRaises(m.FrozenNamespaceError):
            del F.a

    def test_frozen_error_is_attribute_error(self):
        self.assertTrue(issubclass(m.FrozenNamespaceError, AttributeError))


class TestModuleMetaclasses(u.TestCase):
    def test_module_meta_registers_submodule(self):
        class MySub(metaclass=m.ModuleMeta):
            value = 42

        self.assertIs(sys.modules["test_novelty_namespace.MySub"], MySub)

    def test_frozen_module_meta_is_frozen(self):
        class FrozenSub(metaclass=m.FrozenModuleMeta):
            value = 1

        self.assertEqual(FrozenSub.value, 1)
        with self.assertRaises(m.FrozenNamespaceError):
            FrozenSub.value = 2

    def test_main_module_name_is_top_level(self):
        class InMain(metaclass=m.ModuleMeta):
            __module__ = "__main__"

        self.assertIn("InMain", sys.modules)
        self.assertIs(sys.modules["InMain"], InMain)


class TestMetaclassCompatibility(u.TestCase):
    def test_incompatible_metaclass_rejected(self):
        class OtherMeta(type): ...

        with self.assertRaises(TypeError):

            class Bad(metaclass=m.NamespaceMeta, **{"metaclass": OtherMeta}): ...


class TestExtractDict(u.TestCase):
    def test_copy_by_default(self):
        class NS(metaclass=m.NamespaceMeta):
            a = 1
            b = 2

        d = m.get_dict(NS)
        self.assertEqual(d["a"], 1)
        self.assertEqual(d["b"], 2)
        d["a"] = 99
        self.assertEqual(NS.a, 1)

    def test_writethrough_returns_internal_dict(self):
        class NS(metaclass=m.NamespaceMeta):
            a = 1

        d = m.get_dict(NS, writethrough=True)
        self.assertIs(d, m.get_dict(NS, writethrough=True))
        d["a"] = 2
        self.assertEqual(NS.a, 2)

    def test_writethrough_on_frozen_raises(self):
        class F(metaclass=m.FrozenNamespaceMeta):
            a = 1

        with self.assertRaises(m.FrozenNamespaceError):
            m.get_dict(F, writethrough=True)

    def test_copy_of_frozen_works(self):
        class F(metaclass=m.FrozenNamespaceMeta):
            a = 1

        d = m.get_dict(F)
        self.assertEqual(d["a"], 1)
        self.assertIsInstance(d, frozendict)


class TestGetName(u.TestCase):
    def test_qualified_name_includes_module(self):
        class Named(metaclass=m.NamespaceMeta): ...

        self.assertEqual(m.get_name(Named), "test_novelty_namespace.Named")
        self.assertEqual(m.get_name(Named, qualified=False), "Named")


class TestAllExport(u.TestCase):
    def test_all_names_exist(self):
        for name in m.__all__:
            self.assertTrue(hasattr(m, name), f"missing export: {name}")

    def test_private_helpers_removed(self):
        for name in (
            "a",
            "r",
            "u",
            "module",
            "namespace",
            "frozenns",
            "frozenmod",
            "TYPE_CHECKING",
            "annotations",
        ):
            self.assertFalse(hasattr(m, name), f"leaked private name: {name}")


class TestAssertNamespace(u.TestCase):
    def test_accepts_namespace(self):
        class NS(metaclass=m.NamespaceMeta): ...

        self.assertIsNone(m.assert_namespace(NS))

    def test_rejects_non_namespace(self):
        for obj in (None, 1, "s", object(), type, {}):
            with self.assertRaises(TypeError) as cm:
                m.assert_namespace(obj)
            self.assertIn(type(obj).__name__, str(cm.exception))

    def test_rejects_instance_of_namespace_class(self):
        inst = object.__new__(m.Namespace)
        with self.assertRaises(RuntimeError):
            m.assert_namespace(inst)


class TestIsNamespace(u.TestCase):
    def test_true_for_namespace(self):
        class NS(metaclass=m.NamespaceMeta): ...

        self.assertTrue(m.is_namespace(NS))

    def test_true_for_frozen_namespace(self):
        class F(metaclass=m.FrozenNamespaceMeta): ...

        self.assertTrue(m.is_namespace(F))

    def test_true_for_module(self):
        class Sub(metaclass=m.ModuleMeta): ...

        self.assertTrue(m.is_namespace(Sub))

    def test_false_for_non_namespace(self):
        for obj in (None, 1, "s", object(), type, {}, m.Namespace):
            self.assertFalse(m.is_namespace(obj))

    def test_dangling_namespace_raises(self):
        ns = m.Namespace("dangling", (), {})
        m._.pop(id(ns), None)
        with self.assertRaises(RuntimeError, msg="dangling namespace"):
            m.is_namespace(ns)


class TestIsFrozen(u.TestCase):
    def test_false_for_mutable_namespace(self):
        class NS(metaclass=m.NamespaceMeta): ...

        self.assertFalse(m.is_frozen(NS))

    def test_true_for_frozen_namespace(self):
        class F(metaclass=m.FrozenNamespaceMeta): ...

        self.assertTrue(m.is_frozen(F))

    def test_false_for_module(self):
        class Sub(metaclass=m.ModuleMeta): ...

        self.assertFalse(m.is_frozen(Sub))

    def test_true_for_frozen_module(self):
        class FrozenSub(metaclass=m.FrozenModuleMeta): ...

        self.assertTrue(m.is_frozen(FrozenSub))

    def test_rejects_non_namespace(self):
        with self.assertRaises(TypeError):
            m.is_frozen(object())


class TestIsModule(u.TestCase):
    def test_true_for_module(self):
        class Sub(metaclass=m.ModuleMeta): ...

        self.assertTrue(m.is_module(Sub))

    def test_true_for_frozen_module(self):
        class FrozenSub(metaclass=m.FrozenModuleMeta): ...

        self.assertTrue(m.is_module(FrozenSub))

    def test_false_for_plain_namespace(self):
        class NS(metaclass=m.NamespaceMeta): ...

        self.assertFalse(m.is_module(NS))

    def test_false_for_frozen_namespace(self):
        class F(metaclass=m.FrozenNamespaceMeta): ...

        self.assertFalse(m.is_module(F))

    def test_rejects_non_namespace(self):
        with self.assertRaises(TypeError):
            m.is_module(object())


class TestGetParents(u.TestCase):
    def test_no_bases(self):
        class NS(metaclass=m.NamespaceMeta): ...

        self.assertEqual(m.get_parents(NS), ())

    def test_single_base(self):
        class Base(metaclass=m.NamespaceMeta): ...

        class Derived(Base): ...

        self.assertEqual(m.get_parents(Derived), (Base,))

    def test_multiple_bases_preserve_order(self):
        class A(metaclass=m.NamespaceMeta): ...

        class B(metaclass=m.NamespaceMeta): ...

        class C(A, B): ...

        self.assertEqual(m.get_parents(C), (A, B))

    def test_transitive_not_included(self):
        class A(metaclass=m.NamespaceMeta): ...

        class B(A): ...

        class C(B): ...

        self.assertEqual(m.get_parents(C), (B,))
        self.assertEqual(m.get_parents(A), ())


class TestReplace(u.TestCase):
    def test_identity_when_nothing_replaced(self):
        class NS(metaclass=m.NamespaceMeta):
            a = 1
            b = 2

        copy = m.replace(NS)
        self.assertIsNot(copy, NS)
        self.assertIsInstance(copy, m.Namespace)
        self.assertEqual(copy.a, 1)
        self.assertEqual(copy.b, 2)
        self.assertEqual(m.get_name(copy), m.get_name(NS))
        self.assertEqual(m.get_parents(copy), m.get_parents(NS))

    def test_replacement_is_independent(self):
        class NS(metaclass=m.NamespaceMeta):
            a = 1

        copy = m.replace(NS)
        copy.a = 99
        self.assertEqual(NS.a, 1)

    def test_original_dict_unchanged(self):
        class NS(metaclass=m.NamespaceMeta):
            a = 1

        m.replace(NS, attrs={"a": 2})
        self.assertEqual(NS.a, 1)

    def test_name_override(self):
        class NS(metaclass=m.NamespaceMeta): ...

        copy = m.replace(NS, name="Renamed")
        self.assertEqual(m.get_name(copy, qualified=False), "Renamed")

    def test_bases_override(self):
        class A(metaclass=m.NamespaceMeta):
            x = "A"

        class B(metaclass=m.NamespaceMeta):
            y = "B"

        class Derived(A): ...

        copy = m.replace(Derived, bases=(B,))
        self.assertEqual(m.get_parents(copy), (B,))
        self.assertEqual(copy.y, "B")
        with self.assertRaises(AttributeError):
            copy.x

    def test_attrs_update_merges(self):
        class NS(metaclass=m.NamespaceMeta):
            a = 1
            b = 2

        copy = m.replace(NS, attrs={"b": 20, "c": 3})
        self.assertEqual(copy.a, 1)
        self.assertEqual(copy.b, 20)
        self.assertEqual(copy.c, 3)

    def test_meta_override(self):
        class NS(metaclass=m.NamespaceMeta):
            a = 1

        copy = m.replace(NS, meta=m.FrozenNamespaceMeta)
        self.assertTrue(m.is_frozen(copy))
        self.assertEqual(copy.a, 1)

    def test_meta_override_module(self):
        class Sub(metaclass=m.ModuleMeta): ...

        copy = m.replace(Sub, meta=m.FrozenModuleMeta, name="Sub2")
        self.assertTrue(m.is_module(copy))
        self.assertTrue(m.is_frozen(copy))

        with self.assertRaises(
            KeyError, msg="name not passed or conflicts with an existing module"
        ):
            m.replace(Sub, meta=m.ModuleMeta)

    def test_preserves_frozen_type(self):
        class F(metaclass=m.FrozenNamespaceMeta):
            a = 1

        copy = m.replace(F)
        self.assertTrue(m.is_frozen(copy))
        self.assertEqual(copy.a, 1)

    def test_frozen_attrs_stay_frozen(self):
        class F(metaclass=m.FrozenNamespaceMeta):
            a = 1

        copy = m.replace(F, attrs={"b": 2})
        self.assertTrue(m.is_frozen(copy))
        self.assertEqual(copy.b, 2)
        with self.assertRaises(m.FrozenNamespaceError):
            copy.b = 3

    def test_replace_does_not_clone_identity_of_attrs(self):
        _ = object()

        class NS(metaclass=m.NamespaceMeta):
            s = _

        copy = m.replace(NS)
        self.assertIs(copy.s, _)

    def test_writethrough_reflects_replacement_attrs(self):
        class NS(metaclass=m.NamespaceMeta):
            a = 1

        copy = m.replace(NS, attrs={"b": 2})
        self.assertEqual(m.get_dict(copy, writethrough=True)["b"], 2)
        with self.assertRaises(KeyError):
            m.get_dict(NS, writethrough=True)["b"]
