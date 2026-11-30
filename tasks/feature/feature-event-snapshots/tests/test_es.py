import unittest

from es import ConcurrencyError, EventStore, Repository


class Counter:
    """Reducer that mutates in place and counts its calls."""

    def __init__(self):
        self.calls = 0

    def __call__(self, state, event):
        self.calls += 1
        state["total"] += event.data
        state["log"].append(event.data)
        return state


def initial():
    return {"total": 0, "log": []}


def make(every=None):
    store = EventStore()
    red = Counter()
    return store, red, Repository(store, red, initial, every)


class LegacyTest(unittest.TestCase):
    def test_append_and_load(self):
        store, red, repo = make()
        for i in range(1, 4):
            self.assertEqual(repo.append("s", "add", i), i)
        state, version = repo.load("s")
        self.assertEqual((state["total"], version), (6, 3))
        state, version = repo.load("s", 2)
        self.assertEqual((state["total"], version), (3, 2))
        self.assertEqual(red.calls, 5)

    def test_unknown_stream_and_concurrency(self):
        store, red, repo = make()
        self.assertEqual(repo.load("nope"), ({"total": 0, "log": []}, 0))
        repo.append("s", "add", 1, expected_version=0)
        with self.assertRaises(ConcurrencyError):
            repo.append("s", "add", 1, expected_version=0)
        self.assertEqual(store.version("s"), 1)


class SnapshotTest(unittest.TestCase):
    def fill(self, repo, n):
        for i in range(1, n + 1):
            repo.append("s", "add", i)

    def test_snapshots_taken_at_multiples(self):
        store, red, repo = make(every=4)
        self.fill(repo, 10)
        self.assertEqual(store.snapshot_versions("s"), [4, 8])
        v, state = store.latest_snapshot("s")
        self.assertEqual((v, state["total"]), (8, 36))
        self.assertEqual(store.latest_snapshot("s", 7)[0], 4)
        self.assertEqual(store.latest_snapshot("s", 7)[1]["total"], 10)
        self.assertIsNone(store.latest_snapshot("s", 3))
        self.assertIsNone(store.latest_snapshot("other"))
        self.assertEqual(store.snapshot_versions("other"), [])

    def test_load_uses_latest_snapshot(self):
        store, red, repo = make(every=4)
        self.fill(repo, 10)
        red.calls = 0
        state, version = repo.load("s")
        self.assertEqual((state["total"], version, red.calls), (55, 10, 2))
        self.assertEqual(state["log"], list(range(1, 11)))

    def test_load_at_snapshot_version_and_time_travel(self):
        store, red, repo = make(every=4)
        self.fill(repo, 10)
        red.calls = 0
        state, _ = repo.load("s", 8)
        self.assertEqual((state["total"], red.calls), (36, 0))
        state, _ = repo.load("s", 5)
        self.assertEqual((state["total"], red.calls), (15, 1))
        red.calls = 0
        state, _ = repo.load("s", 3)
        self.assertEqual((state["total"], red.calls), (6, 3))

    def test_mutating_loaded_state_does_not_corrupt(self):
        store, red, repo = make(every=2)
        self.fill(repo, 4)
        state, _ = repo.load("s")
        state["total"] = -1000
        state["log"].append("junk")
        again, _ = repo.load("s")
        self.assertEqual(again["total"], 10)
        self.assertEqual(again["log"], [1, 2, 3, 4])
        snap = store.latest_snapshot("s")[1]
        snap["log"].append("junk")
        self.assertEqual(store.latest_snapshot("s")[1]["log"], [1, 2, 3, 4])

    def test_snapshot_not_changed_by_later_events(self):
        store, red, repo = make(every=2)
        self.fill(repo, 2)
        self.fill(repo, 1)
        self.assertEqual(store.latest_snapshot("s", 2)[1], {"total": 3, "log": [1, 2]})
        state, _ = repo.load("s")
        self.assertEqual(state["total"], 4)

    def test_initial_not_shared(self):
        store, red, repo = make(every=3)
        s1, _ = repo.load("a")
        s1["total"] = 99
        s2, _ = repo.load("b")
        self.assertEqual(s2["total"], 0)

    def test_failed_append_saves_nothing(self):
        store, red, repo = make(every=2)
        repo.append("s", "add", 1)
        with self.assertRaises(ConcurrencyError):
            repo.append("s", "add", 2, expected_version=0)
        self.assertEqual(store.snapshot_versions("s"), [])
        repo.append("s", "add", 2, expected_version=1)
        self.assertEqual(store.snapshot_versions("s"), [2])

    def test_direct_store_appends_do_not_snapshot(self):
        store, red, repo = make(every=2)
        for i in range(1, 5):
            store.append("s", "add", i)
        self.assertEqual(store.snapshot_versions("s"), [])
        repo.append("s", "add", 5)
        self.assertEqual(store.snapshot_versions("s"), [])
        red.calls = 0
        repo.append("s", "add", 6)
        self.assertEqual(store.snapshot_versions("s"), [6])
        self.assertEqual(store.latest_snapshot("s")[1]["total"], 21)
        red.calls = 0
        repo.load("s")
        self.assertEqual(red.calls, 0)

    def test_independent_streams(self):
        store, red, repo = make(every=2)
        repo.append("a", "add", 1)
        repo.append("b", "add", 10)
        repo.append("b", "add", 10)
        self.assertEqual(store.snapshot_versions("a"), [])
        self.assertEqual(store.snapshot_versions("b"), [2])
        self.assertEqual(repo.load("a")[0]["total"], 1)

    def test_validation(self):
        store, red, repo = make(every=2)
        for bad in (0, -1, 2.0, True, "3"):
            with self.assertRaises(ValueError):
                Repository(store, red, initial, bad)
        repo.append("s", "add", 1)
        for bad in (-1, 2):
            with self.assertRaises(ValueError):
                repo.load("s", bad)
        for bad in (0, 2):
            with self.assertRaises(ValueError):
                store.save_snapshot("s", bad, {})
        store.save_snapshot("s", 1, {"total": 5, "log": []})
        store.save_snapshot("s", 1, {"total": 7, "log": []})
        self.assertEqual(store.latest_snapshot("s")[1]["total"], 7)


if __name__ == "__main__":
    unittest.main()
