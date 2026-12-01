import random
import unittest
from fractions import Fraction

from quota import allocate


def brute(total, items):
    """Reference by bisection with exact Fractions (slow, for small inputs)."""
    def x_of(L):
        return [min(Fraction(hi), max(Fraction(lo), w * L)) for w, lo, hi in items]
    lo_l, hi_l = Fraction(0), Fraction(max([hi for _, _, hi in items] + [1]) + 1)
    # exact search over candidate breakpoints
    cands = sorted({Fraction(lo, w) for w, lo, hi in items} | {Fraction(hi, w) for w, lo, hi in items} | {Fraction(0)})
    prev = None
    L = None
    for c in cands:
        if sum(x_of(c)) >= total:
            if prev is None:
                L = c
            else:
                a, b = sum(x_of(prev)), sum(x_of(c))
                L = c if b == a else prev + (c - prev) * (total - a) / (b - a)
            break
        prev = c
    if L is None:
        L = cands[-1]
    xs = x_of(L)
    fl = [x.numerator // x.denominator for x in xs]
    rem = [(-(x - f), i) for i, (x, f) in enumerate(zip(xs, fl)) if x != f]
    rem.sort()
    k = total - sum(fl)
    for _, i in rem[:k]:
        fl[i] += 1
    return fl


def brute_tree(total, items):
    def eff(n):
        if len(n) == 3:
            return (n[0], n[1], n[2], None)
        es = [eff(c) for c in n[3]]
        return (n[0], max(n[1], sum(e[1] for e in es)), min(n[2], sum(e[2] for e in es)), es)

    def dist(total, es):
        amts = brute(total, [(e[0], e[1], e[2]) for e in es])
        return [a if e[3] is None else dist(a, e[3]) for a, e in zip(amts, es)]
    return dist(total, [eff(n) for n in items])


class GroupTest(unittest.TestCase):
    def test_spec_examples(self):
        self.assertEqual(allocate(10, [(1, 0, 100, [(1, 0, 3), (1, 0, 100)]), (1, 0, 100, [])]), [[3, 7], []])
        self.assertEqual(allocate(9, [(1, 5, 100, [(1, 0, 100), (1, 0, 100)]), (4, 0, 100)]), [[3, 2], 4])

    def test_group_weight_and_children(self):
        items = [(3, 0, 1000, [(1, 0, 100), (1, 0, 100)]), (1, 0, 1000, [(5, 0, 100)])]
        self.assertEqual(allocate(40, items), [[15, 15], [10]])
        # group weight decides the parent split, children weights the inner split
        items = [(1, 0, 1000, [(1, 0, 100), (3, 0, 100)]), (1, 0, 1000, [(1, 0, 100), (1, 0, 100)])]
        self.assertEqual(allocate(20, items), [[3, 7], [5, 5]])

    def test_group_cap_limits_children(self):
        items = [(1, 0, 6, [(1, 0, 100), (1, 0, 100)]), (1, 0, 100, [(1, 0, 100)])]
        self.assertEqual(allocate(20, items), [[3, 3], [14]])

    def test_group_cap_larger_than_children_sum(self):
        items = [(5, 0, 100, [(1, 0, 2), (1, 0, 3)]), (1, 0, 100)]
        self.assertEqual(allocate(20, items), [[2, 3], 15])

    def test_group_min_from_children(self):
        items = [(1, 0, 100, [(1, 4, 100), (1, 3, 100)]), (6, 0, 100)]
        self.assertEqual(allocate(10, items), [[4, 3], 3])

    def test_rounding_is_per_level(self):
        # inner rounding uses the integer the group received, not global remainders
        items = [(1, 0, 100, [(1, 0, 100)] * 3), (1, 0, 100, [(1, 0, 100)] * 3)]
        self.assertEqual(allocate(7, items), [[2, 1, 1], [1, 1, 1]])
        self.assertEqual(allocate(5, items), [[1, 1, 1], [1, 1, 0]])

    def test_nested_groups(self):
        items = [(1, 0, 100, [(1, 0, 100, [(1, 0, 5), (1, 0, 100)]), (2, 0, 100)]), (1, 0, 100)]
        r = allocate(30, items)
        self.assertEqual(r, brute_tree(30, items))
        self.assertEqual(r[1], 15)

    def test_group_errors(self):
        with self.assertRaises(ValueError):
            allocate(10, [(1, 5, 4, [(1, 0, 9)])])
        with self.assertRaises(ValueError):
            allocate(10, [(1, 0, 9, [(0, 0, 9)])])
        with self.assertRaises(ValueError):
            allocate(10, [(1, 0, 9, [(1, -1, 9)])])
        with self.assertRaises(ValueError):
            allocate(10, [(1, 0, 3, [(1, 4, 9)])])      # lo_eff 4 > hi_eff 3
        with self.assertRaises(ValueError):
            allocate(10, [(1, 6, 9, [(1, 0, 5)])])      # hi_eff 5 < lo_eff 6
        with self.assertRaises(ValueError):
            allocate(10, [(1, 3, 9, []), (1, 0, 5)])    # empty group with lo > 0
        with self.assertRaises(ValueError):
            allocate(20, [(1, 0, 9, [(1, 0, 2), (1, 0, 3)]), (1, 0, 10)])  # hi_eff sum 15 < 20
        with self.assertRaises(ValueError):
            allocate(4, [(1, 0, 9, [(1, 3, 5), (1, 3, 5)])])  # lo_eff 6 > 4

    def test_random_trees_against_brute(self):
        rnd = random.Random(1234)

        def gen(depth):
            if depth == 0 or rnd.random() < 0.55:
                lo = rnd.choice([0, 0, rnd.randint(0, 4)])
                return (rnd.randint(1, 6), lo, lo + rnd.choice([0, rnd.randint(0, 4), rnd.randint(0, 20)]))
            kids = [gen(depth - 1) for _ in range(rnd.randint(0, 3))]
            lo = rnd.choice([0, 0, rnd.randint(0, 6)])
            return (rnd.randint(1, 6), lo, lo + rnd.choice([0, rnd.randint(0, 6), rnd.randint(0, 30)]), kids)

        def eff(n):
            if len(n) == 3:
                return n[1], n[2]
            es = [eff(c) for c in n[3]]
            return max(n[1], sum(e[0] for e in es)), min(n[2], sum(e[1] for e in es))

        def valid(n):
            if len(n) == 3:
                return True
            return all(valid(c) for c in n[3]) and eff(n)[0] <= eff(n)[1]
        done = 0
        while done < 150:
            items = [gen(3) for _ in range(rnd.randint(1, 4))]
            if not all(valid(n) for n in items):
                continue
            es = [eff(n) for n in items]
            slo, shi = sum(e[0] for e in es), sum(e[1] for e in es)
            total = rnd.randint(slo, shi)
            self.assertEqual(allocate(total, items), brute_tree(total, items), (total, items))
            done += 1


class ExamplesTest(unittest.TestCase):
    def test_spec_examples(self):
        self.assertEqual(allocate(10, [(1, 0, 100)] * 3), [4, 3, 3])
        self.assertEqual(allocate(10, [(1, 0, 2), (1, 0, 100), (1, 0, 100)]), [2, 4, 4])
        self.assertEqual(allocate(10, [(1, 4, 100), (1, 0, 100)]), [5, 5])
        self.assertEqual(allocate(10, [(1, 8, 100), (1, 0, 100)]), [8, 2])
        self.assertEqual(allocate(7, [(2, 0, 100), (1, 0, 100)]), [5, 2])

    def test_empty_and_zero(self):
        self.assertEqual(allocate(0, []), [])
        self.assertEqual(allocate(0, [(1, 0, 5), (3, 0, 0)]), [0, 0])
        self.assertEqual(allocate(5, [(1, 5, 5)]), [5])
        self.assertEqual(allocate(5, [(3, 0, 9)]), [5])

    def test_proportional_exact(self):
        self.assertEqual(allocate(60, [(1, 0, 100), (2, 0, 100), (3, 0, 100)]), [10, 20, 30])
        self.assertEqual(allocate(100, [(1, 0, 100), (1, 0, 100), (1, 0, 100), (1, 0, 100)]), [25] * 4)

    def test_remainder_ties_prefer_low_index(self):
        self.assertEqual(allocate(2, [(1, 0, 9)] * 5), [1, 1, 0, 0, 0])
        self.assertEqual(allocate(11, [(1, 0, 9)] * 4), [3, 3, 3, 2])
        # item 0 is capped, the rest share equally with remainders tied
        self.assertEqual(allocate(11, [(1, 0, 1), (1, 0, 9), (1, 0, 9), (1, 0, 9)]), [1, 4, 3, 3])
        # items at their bounds never receive extra units
        self.assertEqual(allocate(8, [(1, 3, 3), (1, 0, 9), (1, 0, 9)]), [3, 3, 2])

    def test_larger_remainder_beats_lower_index(self):
        # ideal 14/3, 7/3, 7/3... weights 3,1,1 total 8: x = 4.8, 1.6, 1.6 -> floors 4,1,1 k=2
        self.assertEqual(allocate(8, [(3, 0, 99), (1, 0, 99), (1, 0, 99)]), [5, 2, 1])
        self.assertEqual(allocate(8, [(1, 0, 99), (3, 0, 99), (1, 0, 99)]), [2, 5, 1])
        self.assertEqual(allocate(8, [(1, 0, 99), (1, 0, 99), (3, 0, 99)]), [2, 1, 5])

    def test_cascading_caps(self):
        # shares 1/2/3/4 with caps 1,3,5,100
        self.assertEqual(allocate(30, [(1, 0, 1), (2, 0, 3), (3, 0, 5), (4, 0, 100)]), [1, 3, 5, 21])
        # total 10: L=1 gives x=1,2,3,4 exactly
        self.assertEqual(allocate(10, [(1, 0, 1), (2, 0, 3), (3, 0, 5), (4, 0, 100)]), [1, 2, 3, 4])
        # total 12: first capped at 1, L = 11/9, ideal 1, 2.44, 3.67, 4.89
        self.assertEqual(allocate(12, [(1, 0, 1), (2, 0, 3), (3, 0, 5), (4, 0, 100)]), [1, 2, 4, 5])

    def test_lo_dominates_then_caps(self):
        self.assertEqual(allocate(12, [(1, 6, 100), (1, 0, 100), (4, 0, 100)]), [6, 1, 5])
        self.assertEqual(allocate(30, [(1, 6, 100), (1, 0, 100), (4, 0, 100)]), [6, 5, 19])
        self.assertEqual(allocate(20, [(1, 6, 100), (1, 0, 100), (4, 0, 100)]), [6, 3, 11])

    def test_flat_region_and_all_at_bounds(self):
        self.assertEqual(allocate(9, [(5, 2, 2), (7, 3, 3), (1, 4, 4)]), [2, 3, 4])
        self.assertEqual(allocate(12, [(1, 0, 4)] * 3), [4, 4, 4])
        self.assertEqual(allocate(12, [(1, 4, 9)] * 3), [4, 4, 4])
        self.assertEqual(allocate(10, [(1, 0, 4), (1, 0, 4), (1, 2, 2)]), [4, 4, 2])

    def test_big_numbers_need_exact_arithmetic(self):
        big = 10 ** 18
        self.assertEqual(allocate(big, [(1, 0, big)] * 3), [333333333333333334, 333333333333333333, 333333333333333333])
        w = 2 ** 61 + 1
        r = allocate(10 ** 20 + 7, [(w, 0, 10 ** 30), (w + 2, 0, 10 ** 30)])
        self.assertEqual(sum(r), 10 ** 20 + 7)
        self.assertEqual(r, brute(10 ** 20 + 7, [(w, 0, 10 ** 30), (w + 2, 0, 10 ** 30)]))
        items = [(10 ** 15 + 1, 0, 10 ** 17), (10 ** 15, 0, 10 ** 17), (10 ** 15 - 1, 0, 10 ** 17)]
        self.assertEqual(allocate(10 ** 17, items), brute(10 ** 17, items))

    def test_validation(self):
        bad = [(-1, [(1, 0, 1)]), (1, [(0, 0, 5)]), (1, [(-2, 0, 5)]), (1, [(1, -1, 5)]), (1, [(1, 3, 2)]),
               (5, [(1, 3, 4), (1, 3, 4)]), (9, [(1, 0, 4), (1, 0, 4)]), (1, []), (11, [(1, 0, 5), (1, 0, 5)])]
        for total, items in bad:
            with self.assertRaises(ValueError, msg=(total, items)):
                allocate(total, items)
        self.assertEqual(allocate(10, [(1, 5, 5), (1, 5, 5)]), [5, 5])
        self.assertEqual(allocate(6, [(1, 3, 4), (1, 3, 4)]), [3, 3])
        self.assertEqual(allocate(8, [(1, 3, 4), (1, 3, 4)]), [4, 4])

    def test_input_not_modified(self):
        items = [(1, 0, 2), (2, 1, 9)]
        copy = list(items)
        allocate(7, items)
        self.assertEqual(items, copy)

    def test_random_against_brute(self):
        rnd = random.Random(1234)
        for _ in range(300):
            n = rnd.randint(1, 7)
            items = []
            for _ in range(n):
                lo = rnd.choice([0, 0, rnd.randint(0, 6)])
                hi = lo + rnd.choice([0, rnd.randint(0, 5), rnd.randint(0, 30)])
                items.append((rnd.randint(1, 9), lo, hi))
            slo = sum(i[1] for i in items)
            shi = sum(i[2] for i in items)
            total = rnd.randint(slo, shi)
            got = allocate(total, items)
            self.assertEqual(got, brute(total, items), (total, items))
            self.assertEqual(sum(got), total)
            for g, (_, lo, hi) in zip(got, items):
                self.assertTrue(lo <= g <= hi)


class PerformanceTest(unittest.TestCase):
    def test_staggered_caps(self):
        n = 20000
        items = [(1, 0, i + 1) for i in range(n)]
        total = sum(range(1, n + 1)) // 2
        got = allocate(total, items)
        self.assertEqual(sum(got), total)
        for g, (_, lo, hi) in zip(got, items):
            self.assertTrue(lo <= g <= hi)
        capped = [g for g, (_, _, hi) in zip(got, items) if g == hi]
        self.assertTrue(len(capped) > n // 4)

    def test_random_large(self):
        rnd = random.Random(1234)
        n = 20000
        items = []
        for _ in range(n):
            lo = rnd.randint(0, 50)
            items.append((rnd.randint(1, 10 ** 6), lo, lo + rnd.randint(0, 5000)))
        total = sum(i[1] for i in items) + sum(i[2] - i[1] for i in items) // 3
        got = allocate(total, items)
        self.assertEqual(sum(got), total)
        for g, (_, lo, hi) in zip(got, items):
            self.assertTrue(lo <= g <= hi)
        # compare with exact check of the defining property via the level of an interior item
        interior = [(g, w) for g, (w, lo, hi) in zip(got, items) if lo < g < hi]
        self.assertTrue(len(interior) > 100)
        ratios = [Fraction(g, w) for g, w in interior]
        spread = max(ratios) - min(ratios)
        # each interior share is within one unit of weight*L, so g/w differs by at most 1/w_min_interior
        self.assertLess(spread, Fraction(2, min(w for _, w in interior)))
        self.assertEqual(got, allocate(total, items))

    def test_chain_of_many_equal_levels(self):
        n = 20000
        items = [(i + 1, 0, 3 * (i + 1)) for i in range(n)]
        total = sum(3 * (i + 1) for i in range(n)) - 7
        got = allocate(total, items)
        self.assertEqual(sum(got), total)
        self.assertEqual(sum(1 for g, (_, _, hi) in zip(got, items) if g < hi), 7)
        # items that lost a unit have the smallest-weight-adjusted deficit; deficits are in the last positions? check bounds only
        for g, (_, _, hi) in zip(got, items):
            self.assertTrue(hi - 1 <= g <= hi)

    def test_large_tree(self):
        rnd = random.Random(1234)
        groups = []
        for g in range(200):
            kids = []
            for _ in range(90):
                lo = rnd.randint(0, 20)
                kids.append((rnd.randint(1, 10 ** 9), lo, lo + rnd.randint(0, 3000)))
            groups.append((rnd.randint(1, 10 ** 6), rnd.choice([0, 100]), rnd.choice([10 ** 6, 20000, 40000]), kids))
        total = 2_000_000
        got = allocate(total, groups)
        flat = [x for g in got for x in g]
        self.assertEqual(sum(flat), total)
        for g, r in zip(groups, got):
            self.assertEqual(len(r), 90)
            self.assertTrue(g[1] <= sum(r) <= g[2])
            for kid, a in zip(g[3], r):
                self.assertTrue(kid[1] <= a <= kid[2])
        self.assertEqual(got, allocate(total, groups))
