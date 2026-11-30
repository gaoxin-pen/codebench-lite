import unittest

from sheet import CycleError, FormulaError, Sheet


def chain():
    s = Sheet()
    s.set("A1", 1)
    s.set("B1", "=A1+1")
    s.set("C1", "=B1*2")
    s.set("D1", 10)
    s.set("E1", "=D1+C1")
    s.set("F1", "=D1")
    return s


class LegacyTest(unittest.TestCase):
    def test_values(self):
        s = chain()
        self.assertEqual([s.get(c) for c in ("A1", "B1", "C1", "E1", "Z9")], [1, 2, 4, 14, 0])

    def test_formula_syntax(self):
        s = Sheet()
        s.set("A1", "=-(2+3)*4 - -1")
        self.assertEqual(s.get("A1"), -19)
        self.assertEqual(s.raw("A1"), "=-(2+3)*4 - -1")
        for bad in ("=1+", "=(1", "=1 2", "=a1", "=2/3", "=", "abc", "1.5"):
            with self.assertRaises(FormulaError):
                s.set("B1", bad)
        self.assertEqual(s.raw("B1"), "")

    def test_clear_cell(self):
        s = chain()
        s.set("A1", "")
        self.assertEqual(s.get("B1"), 1)
        self.assertEqual(s.raw("A1"), "")


class CachingTest(unittest.TestCase):
    def test_chain_evaluated_once_each(self):
        s = chain()
        self.assertEqual(s.get("E1"), 14)
        self.assertEqual(s.evaluations, 3)  # B1, C1, E1
        self.assertEqual(s.get("E1"), 14)
        self.assertEqual(s.get("C1"), 4)
        self.assertEqual(s.evaluations, 3)

    def test_only_dependents_invalidated_and_lazily(self):
        s = chain()
        s.get("E1")
        s.get("F1")
        base = s.evaluations
        s.set("A1", 2)
        self.assertEqual(s.evaluations, base)  # lazy
        self.assertEqual(s.get("C1"), 6)
        self.assertEqual(s.evaluations, base + 2)  # B1, C1
        self.assertEqual(s.get("F1"), 10)
        self.assertEqual(s.evaluations, base + 2)  # F1 untouched
        self.assertEqual(s.get("E1"), 16)
        self.assertEqual(s.evaluations, base + 3)

    def test_no_early_cutoff(self):
        s = Sheet()
        s.set("A1", 5)
        s.set("B1", "=A1*0")
        s.set("C1", "=B1+1")
        s.get("C1")
        base = s.evaluations
        s.set("A1", 7)
        self.assertEqual(s.get("C1"), 1)
        self.assertEqual(s.evaluations, base + 2)

    def test_same_raw_is_noop(self):
        s = chain()
        s.get("E1")
        base = s.evaluations
        s.set("A1", "1")
        s.set("B1", "=A1+1")
        s.set("Q1", "")
        s.get("E1")
        self.assertEqual(s.evaluations, base)
        s.set("A1", "01")  # different text, so a real change
        s.get("E1")
        self.assertEqual(s.evaluations, base + 3)

    def test_unset_cell_to_zero_is_a_change(self):
        s = Sheet()
        s.set("B1", "=A1+1")
        s.get("B1")
        s.set("A1", 0)
        s.get("B1")
        self.assertEqual(s.evaluations, 2)

    def test_dependencies_follow_formula_changes(self):
        s = Sheet()
        s.set("A1", 1)
        s.set("A2", 100)
        s.set("B1", "=A1")
        self.assertEqual(s.get("B1"), 1)
        s.set("B1", "=A2+A2")
        self.assertEqual(s.get("B1"), 200)
        base = s.evaluations
        s.set("A1", 5)
        self.assertEqual(s.get("B1"), 200)
        self.assertEqual(s.evaluations, base)
        s.set("A2", 1)
        self.assertEqual(s.get("B1"), 2)
        self.assertEqual(s.evaluations, base + 1)

    def test_formula_replaced_by_literal_drops_deps(self):
        s = Sheet()
        s.set("A1", 1)
        s.set("B1", "=A1")
        s.get("B1")
        s.set("B1", 9)
        base = s.evaluations
        s.set("A1", 2)
        self.assertEqual(s.get("B1"), 9)
        self.assertEqual(s.evaluations, base)

    def test_clearing_invalidates_dependents(self):
        s = chain()
        s.get("E1")
        s.set("D1", "")
        self.assertEqual(s.get("E1"), 4)
        self.assertEqual(s.get("F1"), 0)


class CycleTest(unittest.TestCase):
    def test_self_and_indirect_cycles_rejected(self):
        s = chain()
        self.assertEqual(s.get("E1"), 14)
        base = s.evaluations
        for name, raw in (("A1", "=A1"), ("A1", "=E1+1"), ("B1", "=C1"), ("D1", "=2*F1")):
            with self.assertRaises(CycleError):
                s.set(name, raw)
        self.assertEqual(s.raw("A1"), "1")
        self.assertEqual(s.raw("D1"), "10")
        self.assertEqual(s.get("E1"), 14)
        self.assertEqual(s.evaluations, base)  # nothing was invalidated
        s.set("A1", 3)
        self.assertEqual(s.get("E1"), 18)

    def test_failed_set_keeps_old_dependencies(self):
        s = Sheet()
        s.set("A1", 1)
        s.set("B1", "=A1")
        s.set("C1", "=B1")
        with self.assertRaises(CycleError):
            s.set("B1", "=C1")
        s.set("A1", 4)
        self.assertEqual(s.get("C1"), 4)

    def test_cycle_checked_even_if_cell_unread(self):
        s = Sheet()
        s.set("A1", "=B1")
        with self.assertRaises(CycleError):
            s.set("B1", "=A1+1")
        self.assertEqual(s.get("A1"), 0)
        self.assertEqual(s.get("B1"), 0)
        s.set("B1", 5)
        self.assertEqual(s.get("A1"), 5)

    def test_diamond_is_fine(self):
        s = Sheet()
        s.set("A1", 1)
        s.set("B1", "=A1+1")
        s.set("C1", "=A1+2")
        s.set("D1", "=B1+C1")
        self.assertEqual(s.get("D1"), 5)
        self.assertEqual(s.evaluations, 3)
        s.set("A1", 2)
        self.assertEqual(s.get("D1"), 7)
        self.assertEqual(s.evaluations, 6)

    def test_bad_formula_leaves_sheet_unchanged(self):
        s = chain()
        s.get("E1")
        base = s.evaluations
        with self.assertRaises(FormulaError):
            s.set("B1", "=A1+")
        self.assertEqual(s.get("E1"), 14)
        self.assertEqual(s.evaluations, base)
        self.assertEqual(s.raw("B1"), "=A1+1")


if __name__ == "__main__":
    unittest.main()
