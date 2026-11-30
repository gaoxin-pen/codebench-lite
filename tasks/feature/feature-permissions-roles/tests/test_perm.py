import unittest

from perm import PermError, Policy


class LegacyTest(unittest.TestCase):
    def test_allow_exact(self):
        p = Policy()
        p.allow("editor", "doc:write")
        p.assign("ann", "editor")
        self.assertTrue(p.can("ann", "doc:write"))
        self.assertFalse(p.can("ann", "doc:read"))
        self.assertFalse(p.can("bob", "doc:write"))
        self.assertEqual(p.roles_of("ann"), ["editor"])


class InheritanceTest(unittest.TestCase):
    def test_transitive_and_late_edges(self):
        p = Policy()
        p.allow("viewer", "doc:read")
        p.allow("editor", "doc:write")
        p.assign("ann", "admin")
        self.assertFalse(p.can("ann", "doc:read"))
        p.inherit("admin", "editor")
        p.inherit("editor", "viewer")
        p.inherit("editor", "viewer")
        self.assertTrue(p.can("ann", "doc:read"))
        self.assertTrue(p.can("ann", "doc:write"))
        self.assertEqual(p.effective_roles("ann"), ["admin", "editor", "viewer"])
        self.assertEqual(p.effective_roles("nobody"), [])

    def test_cycles(self):
        from perm import CycleError

        p = Policy()
        p.inherit("a", "b")
        p.inherit("b", "c")
        for args in (("a", "a"), ("c", "a"), ("b", "a")):
            with self.assertRaises(CycleError) as ctx:
                p.inherit(*args)
            self.assertIsInstance(ctx.exception, PermError)
        p.assign("u", "c")
        self.assertEqual(p.effective_roles("u"), ["c"])
        p.assign("v", "a")
        self.assertEqual(p.effective_roles("v"), ["a", "b", "c"])

    def test_diamond_is_not_a_cycle(self):
        p = Policy()
        p.inherit("top", "l")
        p.inherit("top", "r")
        p.inherit("l", "base")
        p.inherit("r", "base")
        p.allow("base", "x:y")
        p.assign("u", "top")
        self.assertTrue(p.can("u", "x:y"))


class WildcardTest(unittest.TestCase):
    def test_matches(self):
        from perm.matching import matches

        self.assertTrue(matches("*", "anything:at:all"))
        self.assertTrue(matches("doc:*", "doc:read"))
        self.assertTrue(matches("doc:*", "doc:meta:edit"))
        self.assertFalse(matches("doc:*", "docs:read"))
        self.assertFalse(matches("doc:*", "doc"))
        self.assertFalse(matches("doc*", "doc:read"))
        self.assertFalse(matches("do*c:read", "doc:read"))
        self.assertTrue(matches("doc:read", "doc:read"))
        self.assertFalse(matches("doc:read", "doc:read:x"))

    def test_policy_wildcards(self):
        p = Policy()
        p.allow("admin", "*")
        p.allow("editor", "doc:*")
        p.assign("a", "admin")
        p.assign("e", "editor")
        self.assertTrue(p.can("a", "billing:refund"))
        self.assertTrue(p.can("e", "doc:read"))
        self.assertFalse(p.can("e", "billing:refund"))


class DenyTest(unittest.TestCase):
    def test_deny_beats_allow_same_role(self):
        p = Policy()
        p.allow("r", "doc:*")
        p.deny("r", "doc:delete")
        p.assign("u", "r")
        self.assertTrue(p.can("u", "doc:read"))
        self.assertFalse(p.can("u", "doc:delete"))

    def test_inherited_deny_beats_own_allow(self):
        p = Policy()
        p.deny("restricted", "doc:delete")
        p.allow("admin", "*")
        p.inherit("admin", "restricted")
        p.assign("u", "admin")
        self.assertFalse(p.can("u", "doc:delete"))
        self.assertTrue(p.can("u", "doc:read"))

    def test_deny_from_other_assigned_role(self):
        p = Policy()
        p.allow("a", "x:y")
        p.deny("b", "x:*")
        p.assign("u", "a")
        self.assertTrue(p.can("u", "x:y"))
        p.assign("u", "b")
        self.assertFalse(p.can("u", "x:y"))

    def test_deny_alone_allows_nothing_and_returns_none(self):
        p = Policy()
        self.assertIsNone(p.deny("r", "a:b"))
        self.assertIsNone(p.inherit("r", "s"))
        p.assign("u", "r")
        self.assertFalse(p.can("u", "c:d"))


if __name__ == "__main__":
    unittest.main()
