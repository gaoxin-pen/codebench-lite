import random
import unittest

from scheduler import schedule


def literal(tasks, workers, memory):
    """Direct, slow transcription of the rules in the spec."""
    done = set()
    running = {}  # tid -> (end, worker)
    started = {}
    t = 0
    while len(started) < len(tasks):
        while True:
            for tid in [k for k, (e, w) in running.items() if e <= t]:
                done.add(tid)
                del running[tid]
            busy = {w for _, w in running.values()}
            free = [w for w in range(workers) if w not in busy]
            if not free:
                break
            held = {tasks[k].get("lock") for k in running if tasks[k].get("lock") is not None}
            used = sum(tasks[k].get("mem", 0) for k in running)
            cands = [(spec.get("priority", 0), tid) for tid, spec in tasks.items()
                     if tid not in started and set(spec.get("deps", [])) <= done and spec.get("release", 0) <= t
                     and (spec.get("lock") is None or spec["lock"] not in held)
                     and used + spec.get("mem", 0) <= memory]
            if not cands:
                break
            _, tid = min(cands)
            started[tid] = (t, free[0])
            running[tid] = (t + tasks[tid]["duration"], free[0])
        cand = [e for e, _ in running.values()]
        cand += [s.get("release", 0) for k, s in tasks.items()
                 if k not in started and set(s.get("deps", [])) <= done and s.get("release", 0) > t]
        if not cand:
            break
        t = min(cand)
    return started


class BasicTest(unittest.TestCase):
    def test_spec_example(self):
        tasks = {"a": {"duration": 3}, "b": {"duration": 2, "deps": ["a"]}, "c": {"duration": 1}}
        self.assertEqual(schedule(tasks, 2, 0), {"a": (0, 0), "c": (0, 1), "b": (3, 0)})

    def test_single_worker_priority_then_id(self):
        tasks = {"z": {"duration": 1, "priority": 0}, "b": {"duration": 1, "priority": 1},
                 "a": {"duration": 1, "priority": 1}, "m": {"duration": 1, "priority": -5}}
        self.assertEqual(schedule(tasks, 1, 0), {"m": (0, 0), "z": (1, 0), "a": (2, 0), "b": (3, 0)})

    def test_ids_compare_as_strings(self):
        tasks = {"t10": {"duration": 1}, "t9": {"duration": 1}, "t2": {"duration": 1}}
        self.assertEqual(schedule(tasks, 1, 0), {"t10": (0, 0), "t2": (1, 0), "t9": (2, 0)})

    def test_defaults_and_empty(self):
        self.assertEqual(schedule({}, 3, 0), {})
        self.assertEqual(schedule({"a": {"duration": 0}}, 1, 0), {"a": (0, 0)})
        self.assertEqual(schedule({"a": {"duration": 4, "deps": [], "priority": 0, "lock": None}}, 2, 0), {"a": (0, 0)})

    def test_lowest_free_worker_is_used(self):
        tasks = {"a": {"duration": 5}, "b": {"duration": 1}, "c": {"duration": 1, "deps": ["b"]},
                 "d": {"duration": 1, "deps": ["c"]}, "e": {"duration": 1, "deps": ["d"]}}
        r = schedule(tasks, 3, 0)
        self.assertEqual(r["a"], (0, 0))
        self.assertEqual(r["b"], (0, 1))
        self.assertEqual(r["c"], (1, 1))
        self.assertEqual(r["e"], (3, 1))

    def test_worker_reuse_after_completion_prefers_lowest_index(self):
        tasks = {"a": {"duration": 2}, "b": {"duration": 4}, "c": {"duration": 3},
                 "x": {"duration": 1, "deps": ["a"], "priority": 1}, "y": {"duration": 1, "deps": ["b"], "priority": 2}}
        r = schedule(tasks, 3, 0)
        self.assertEqual([r[k] for k in "abc"], [(0, 0), (0, 1), (0, 2)])
        self.assertEqual(r["x"], (2, 0))
        self.assertEqual(r["y"], (4, 0))

    def test_dependencies_wait_for_completion(self):
        tasks = {"a": {"duration": 5}, "b": {"duration": 1, "deps": ["a", "a"]}, "c": {"duration": 1, "deps": ["b"]}}
        self.assertEqual(schedule(tasks, 4, 0), {"a": (0, 0), "b": (5, 0), "c": (6, 0)})

    def test_simultaneous_completions_all_release_before_next_choice(self):
        tasks = {"a": {"duration": 2}, "b": {"duration": 2},
                 "late_hi": {"duration": 1, "deps": ["b"], "priority": -1},
                 "mid": {"duration": 1, "deps": ["a"], "priority": 0}}
        r = schedule(tasks, 2, 0)
        # at t=2 both a and b are complete, so late_hi (priority -1) goes first on worker 0
        self.assertEqual(r["late_hi"], (2, 0))
        self.assertEqual(r["mid"], (2, 1))


class MemoryTest(unittest.TestCase):
    def test_spec_example(self):
        tasks = {"big": {"duration": 4, "priority": 0, "mem": 8}, "s1": {"duration": 1, "priority": 1, "mem": 3},
                 "s2": {"duration": 1, "priority": 1, "mem": 3}, "tiny": {"duration": 1, "priority": 2, "mem": 2}}
        self.assertEqual(schedule(tasks, 3, 10), {"big": (0, 0), "tiny": (0, 1), "s1": (4, 0), "s2": (4, 1)})

    def test_exact_fit_allowed(self):
        tasks = {"a": {"duration": 2, "mem": 5}, "b": {"duration": 2, "mem": 5}, "c": {"duration": 1, "mem": 1}}
        self.assertEqual(schedule(tasks, 3, 10), {"a": (0, 0), "b": (0, 1), "c": (2, 0)})

    def test_memory_released_at_completion_and_zero_duration(self):
        tasks = {"z": {"duration": 0, "mem": 10, "priority": 0}, "a": {"duration": 3, "mem": 10, "priority": 1}}
        self.assertEqual(schedule(tasks, 2, 10), {"z": (0, 0), "a": (0, 0)})

    def test_big_task_starves_until_everything_else_is_idle(self):
        tasks = {"big": {"duration": 1, "mem": 9, "priority": 0}}
        for i in range(6):
            tasks["s%d" % i] = {"duration": 2, "mem": 2, "priority": 1}
        tasks["first"] = {"duration": 1, "mem": 2, "priority": -1}
        r = schedule(tasks, 4, 10)
        self.assertEqual(r["first"], (0, 0))
        self.assertEqual([r["s0"], r["s1"], r["s2"]], [(0, 1), (0, 2), (0, 3)])
        self.assertEqual(r["s3"], (1, 0))
        self.assertEqual([r["s4"], r["s5"]], [(2, 1), (2, 2)])
        self.assertEqual(r["big"], (4, 0))

    def test_memory_and_lock_combined(self):
        tasks = {"a": {"duration": 3, "mem": 4, "lock": "L", "priority": 0},
                 "b": {"duration": 1, "mem": 1, "lock": "L", "priority": 1},
                 "c": {"duration": 1, "mem": 7, "priority": 2}, "d": {"duration": 1, "mem": 5, "priority": 3}}
        r = schedule(tasks, 3, 10)
        self.assertEqual(r["a"], (0, 0))
        self.assertEqual(r["d"], (0, 1))
        self.assertEqual(r["b"], (3, 0))
        self.assertEqual(r["c"], (3, 1))

    def test_zero_memory_budget(self):
        tasks = {"a": {"duration": 2}, "b": {"duration": 2}}
        self.assertEqual(schedule(tasks, 2, 0), {"a": (0, 0), "b": (0, 1)})


class ReleaseTest(unittest.TestCase):
    def test_release_delays_start(self):
        self.assertEqual(schedule({"a": {"duration": 1, "release": 5}}, 1, 0), {"a": (5, 0)})
        tasks = {"a": {"duration": 2}, "b": {"duration": 1, "deps": ["a"], "release": 1}, "c": {"duration": 1, "release": 10}}
        self.assertEqual(schedule(tasks, 1, 0), {"a": (0, 0), "b": (2, 0), "c": (10, 0)})

    def test_release_and_deps_both_required(self):
        tasks = {"a": {"duration": 2}, "b": {"duration": 1, "deps": ["a"], "release": 10}}
        self.assertEqual(schedule(tasks, 2, 0), {"a": (0, 0), "b": (10, 0)})

    def test_unreleased_urgent_task_does_not_block(self):
        tasks = {"hi": {"duration": 1, "priority": -1, "release": 3}, "lo": {"duration": 10, "priority": 5}}
        self.assertEqual(schedule(tasks, 1, 0), {"lo": (0, 0), "hi": (10, 0)})
        self.assertEqual(schedule(tasks, 2, 0), {"lo": (0, 0), "hi": (3, 1)})

    def test_release_equal_to_completion_time(self):
        tasks = {"a": {"duration": 3}, "b": {"duration": 1, "priority": -1, "release": 3}, "c": {"duration": 1}}
        self.assertEqual(schedule(tasks, 1, 0), {"a": (0, 0), "b": (3, 0), "c": (4, 0)})

    def test_zero_duration_at_release_time(self):
        tasks = {"z": {"duration": 0, "release": 4}, "k": {"duration": 1, "deps": ["z"]}}
        self.assertEqual(schedule(tasks, 1, 0), {"z": (4, 0), "k": (4, 0)})

    def test_release_with_lock_and_memory(self):
        tasks = {"a": {"duration": 2, "lock": "L", "mem": 5, "release": 1},
                 "b": {"duration": 1, "lock": "L", "mem": 1, "priority": 1},
                 "c": {"duration": 1, "mem": 6, "priority": 2}}
        r = schedule(tasks, 3, 10)
        # t=0: b (lock free) and c (1+6 <= 10) start; a is not released yet
        self.assertEqual(r["b"], (0, 0))
        self.assertEqual(r["c"], (0, 1))
        # t=1: b and c complete; a is released
        self.assertEqual(r["a"], (1, 0))

    def test_invalid_release(self):
        with self.assertRaises(ValueError):
            schedule({"a": {"duration": 1, "release": -1}}, 1, 0)
        with self.assertRaises(ValueError):
            schedule({"a": {"duration": 1, "release": 1.5}}, 1, 0)


class LockTest(unittest.TestCase):
    def test_lock_serialises(self):
        tasks = {"a": {"duration": 3, "lock": "db"}, "b": {"duration": 2, "lock": "db"}, "c": {"duration": 4}}
        self.assertEqual(schedule(tasks, 3, 0), {"a": (0, 0), "c": (0, 1), "b": (3, 0)})

    def test_blocked_task_does_not_block_others(self):
        tasks = {"a": {"duration": 5, "lock": "L", "priority": 0}, "b": {"duration": 1, "lock": "L", "priority": 1},
                 "c": {"duration": 1, "priority": 2}, "d": {"duration": 1, "priority": 3}}
        r = schedule(tasks, 2, 0)
        self.assertEqual(r["a"], (0, 0))
        self.assertEqual(r["c"], (0, 1))
        self.assertEqual(r["d"], (1, 1))
        self.assertEqual(r["b"], (5, 0))

    def test_lock_released_at_completion_priority_decides(self):
        tasks = {"a": {"duration": 2, "lock": "L"}, "b": {"duration": 1, "lock": "L", "priority": 5},
                 "c": {"duration": 1, "lock": "L", "priority": 2}, "free": {"duration": 9, "priority": 9}}
        r = schedule(tasks, 3, 0)
        self.assertEqual(r["a"], (0, 0))
        self.assertEqual(r["free"], (0, 1))
        self.assertEqual(r["c"], (2, 0))
        self.assertEqual(r["b"], (3, 0))

    def test_distinct_locks_run_in_parallel(self):
        tasks = {"a": {"duration": 3, "lock": "X"}, "b": {"duration": 3, "lock": "Y"}, "c": {"duration": 3, "lock": "X"}}
        self.assertEqual(schedule(tasks, 2, 0), {"a": (0, 0), "b": (0, 1), "c": (3, 0)})

    def test_lock_released_when_worker_is_not_free(self):
        # one worker: the lock holder finishes, then the worker picks by priority regardless of lock
        tasks = {"a": {"duration": 1, "lock": "L", "priority": 0}, "b": {"duration": 1, "lock": "L", "priority": 1},
                 "c": {"duration": 1, "priority": 2}}
        self.assertEqual(schedule(tasks, 1, 0), {"a": (0, 0), "b": (1, 0), "c": (2, 0)})


class ZeroDurationTest(unittest.TestCase):
    def test_zero_duration_chain_same_instant(self):
        tasks = {"a": {"duration": 0}, "b": {"duration": 0, "deps": ["a"]}, "c": {"duration": 2, "deps": ["b"]}}
        self.assertEqual(schedule(tasks, 1, 0), {"a": (0, 0), "b": (0, 0), "c": (0, 0)})

    def test_zero_duration_releases_higher_priority_before_next_pick(self):
        tasks = {"z": {"duration": 0, "priority": 0}, "hi": {"duration": 3, "deps": ["z"], "priority": -1},
                 "lo": {"duration": 3, "priority": 5}}
        # z starts first (only ready task with priority 0 < 5), completes at once, hi becomes ready and beats lo
        r = schedule(tasks, 1, 0)
        self.assertEqual(r, {"z": (0, 0), "hi": (0, 0), "lo": (3, 0)})

    def test_zero_duration_with_lock_releases_immediately(self):
        tasks = {"a": {"duration": 0, "lock": "L", "priority": 0}, "b": {"duration": 4, "lock": "L", "priority": 1}}
        self.assertEqual(schedule(tasks, 2, 0), {"a": (0, 0), "b": (0, 0)})

    def test_zero_duration_frees_lowest_worker_again(self):
        tasks = {"a": {"duration": 0, "priority": 0}, "b": {"duration": 5, "priority": 1}, "c": {"duration": 5, "priority": 2}}
        # a: worker 0 at t=0 and done; b then also gets worker 0; c gets worker 1
        self.assertEqual(schedule(tasks, 2, 0), {"a": (0, 0), "b": (0, 0), "c": (0, 1)})

    def test_zero_duration_bursts_at_later_time(self):
        tasks = {"a": {"duration": 3}, "z1": {"duration": 0, "deps": ["a"]}, "z2": {"duration": 0, "deps": ["z1"], "priority": -1},
                 "k": {"duration": 1, "deps": ["z2"]}, "other": {"duration": 1, "deps": ["a"], "priority": 3}}
        r = schedule(tasks, 1, 0)
        self.assertEqual(r["z1"], (3, 0))
        self.assertEqual(r["z2"], (3, 0))
        self.assertEqual(r["k"], (3, 0))
        self.assertEqual(r["other"], (4, 0))


class ValidationTest(unittest.TestCase):
    def test_errors(self):
        ok = {"a": {"duration": 1}}
        with self.assertRaises(ValueError):
            schedule(ok, 0, 0)
        with self.assertRaises(ValueError):
            schedule({"a": {"duration": -1}}, 1, 0)
        with self.assertRaises(ValueError):
            schedule({"a": {"duration": 1.5}}, 1, 0)
        with self.assertRaises(ValueError):
            schedule({"a": {"duration": 1, "deps": ["nope"]}}, 1, 0)
        with self.assertRaises(ValueError):
            schedule({"a": {"duration": 1, "deps": ["a"]}}, 1, 0)
        with self.assertRaises(ValueError):
            schedule({"a": {"duration": 1, "deps": ["b"]}, "b": {"duration": 1, "deps": ["c"]},
                      "c": {"duration": 1, "deps": ["a"]}, "d": {"duration": 1}}, 4, 0)
        with self.assertRaises(ValueError):
            schedule(ok, 1, -1)
        with self.assertRaises(ValueError):
            schedule(ok, 1, 1.0)
        with self.assertRaises(ValueError):
            schedule({"a": {"duration": 1, "mem": -1}}, 1, 5)
        with self.assertRaises(ValueError):
            schedule({"a": {"duration": 1, "mem": 1.5}}, 1, 5)
        with self.assertRaises(ValueError):
            schedule({"a": {"duration": 1, "mem": 6}}, 1, 5)
        self.assertEqual(schedule({"a": {"duration": 1, "mem": 5}}, 1, 5), {"a": (0, 0)})

    def test_input_not_modified(self):
        tasks = {"a": {"duration": 1, "deps": []}, "b": {"duration": 1, "deps": ["a"], "lock": "x"}}
        import copy
        snap = copy.deepcopy(tasks)
        schedule(tasks, 2, 0)
        self.assertEqual(tasks, snap)


class RandomAgainstLiteralTest(unittest.TestCase):
    def test_random_small(self):
        rnd = random.Random(1234)
        for case in range(250):
            n = rnd.randint(1, 14)
            ids = ["t%d" % i for i in range(n)]
            rnd.shuffle(ids)
            order = list(ids)
            tasks = {}
            for pos, tid in enumerate(order):
                deps = [order[j] for j in range(pos) if rnd.random() < 0.2]
                tasks[tid] = {"duration": rnd.choice([0, 0, 1, 2, 3, 5]), "deps": deps,
                              "priority": rnd.randint(-2, 2), "lock": rnd.choice([None, None, "A", "B"])}
            for t in tasks.values():
                if rnd.random() < 0.3:
                    del t["priority"]
            items = list(tasks.items())
            rnd.shuffle(items)
            tasks = dict(items)
            w = rnd.randint(1, 4)
            mem = rnd.randint(3, 8)
            for spec in tasks.values():
                spec["mem"] = rnd.choice([0, 1, 2, 3])
                if rnd.random() < 0.4:
                    spec["release"] = rnd.choice([1, 2, 3, 6, 9])
            self.assertEqual(schedule(tasks, w, mem), literal(tasks, w, mem), (case, tasks, w))


class PerformanceTest(unittest.TestCase):
    def test_many_tasks_blocked_on_one_lock(self):
        rnd = random.Random(1234)
        n = 30000
        tasks = {}
        for i in range(n):
            tasks["j%05d" % i] = {"duration": rnd.randint(1, 5), "priority": rnd.randint(0, 3),
                                  "lock": "hot" if i % 4 else None}
        r = schedule(tasks, 16, 0)
        self.assertEqual(len(r), n)
        # tasks on the hot lock never overlap
        spans = sorted((r[k][0], r[k][0] + tasks[k]["duration"]) for k in tasks if tasks[k]["lock"])
        for (s1, e1), (s2, e2) in zip(spans, spans[1:]):
            self.assertLessEqual(e1, s2)
        # spot-check the first starts against priority/id order
        first = sorted(tasks, key=lambda k: (tasks[k]["priority"], k))
        self.assertEqual(r[first[0]], (0, 0))

    def test_matches_literal_on_medium_random(self):
        rnd = random.Random(1234)
        n = 400
        ids = ["n%03d" % i for i in range(n)]
        tasks = {}
        for i, tid in enumerate(ids):
            deps = [ids[j] for j in rnd.sample(range(i), min(i, rnd.randint(0, 3)))] if i else []
            tasks[tid] = {"duration": rnd.choice([0, 1, 2, 3, 7]), "deps": deps, "priority": rnd.randint(0, 4),
                          "lock": rnd.choice([None, None, "a", "b", "c"]), "mem": rnd.choice([0, 1, 2, 4]),
                          "release": rnd.choice([0, 0, 0, 2, 5, 11])}
        self.assertEqual(schedule(tasks, 5, 6), literal(tasks, 5, 6))

    def test_long_chain_and_wide_fanout(self):
        n = 30000
        tasks = {"c%05d" % i: {"duration": 1, "deps": ["c%05d" % (i - 1)] if i else []} for i in range(n)}
        for i in range(n):
            tasks["f%05d" % i] = {"duration": 2, "deps": ["c00000"], "priority": 1}
        r = schedule(tasks, 8, 0)
        self.assertEqual(r["c%05d" % (n - 1)][0], n - 1)
        self.assertEqual(len(r), 2 * n)
        self.assertEqual(r["c00001"], (1, 0))

    def test_zero_duration_flood(self):
        rnd = random.Random(1234)
        n = 30000
        tasks = {}
        for i in range(n):
            tid = "z%05d" % i
            tasks[tid] = {"duration": 0 if i % 3 else 1, "deps": ["z%05d" % rnd.randrange(i)] if i and i % 5 else [],
                          "priority": rnd.randint(0, 2), "lock": rnd.choice([None, "x", "y"])}
        r = schedule(tasks, 4, 0)
        self.assertEqual(len(r), n)
        for tid, spec in tasks.items():
            for d in spec["deps"]:
                self.assertGreaterEqual(r[tid][0], r[d][0] + tasks[d]["duration"])

    def test_many_locks_many_workers(self):
        rnd = random.Random(1234)
        n = 30000
        tasks = {"k%05d" % i: {"duration": rnd.randint(0, 9), "priority": rnd.randint(0, 9),
                               "lock": "L%d" % rnd.randrange(50)} for i in range(n)}
        r = schedule(tasks, 64, 0)
        self.assertEqual(len(r), n)
        by_lock = {}
        for k, (s, w) in r.items():
            by_lock.setdefault(tasks[k]["lock"], []).append((s, s + tasks[k]["duration"]))
        for spans in by_lock.values():
            spans.sort()
            for (s1, e1), (s2, e2) in zip(spans, spans[1:]):
                self.assertLessEqual(e1, s2)

    def test_memory_blocked_heavy_tasks(self):
        rnd = random.Random(1234)
        tasks = {}
        for i in range(12000):
            tasks["big%05d" % i] = {"duration": rnd.randint(1, 4), "priority": 0, "mem": rnd.randint(85, 100)}
        for i in range(18000):
            tasks["small%05d" % i] = {"duration": rnd.randint(1, 4), "priority": rnd.randint(1, 3),
                                      "mem": rnd.randint(1, 8), "lock": rnd.choice([None, None, "p", "q"])}
        r = schedule(tasks, 32, 100)
        self.assertEqual(len(r), 30000)
        events = []
        for k, (s, w) in r.items():
            events.append((s, 1, tasks[k]["mem"]))
            events.append((s + tasks[k]["duration"], 0, tasks[k]["mem"]))
        events.sort()
        used = 0
        for _, kind, m in events:
            used += m if kind else -m
            self.assertLessEqual(used, 100)
        # the first big task cannot start before the first small ones are done unless memory fits
        self.assertEqual(r["big00000"][0], 0)
