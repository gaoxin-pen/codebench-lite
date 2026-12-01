import json
import unittest

from tracker import Blocked, CycleError, NotFound, StorageError, Tracker, ValidationError, run_command


def three():
    t = Tracker()
    for title in ("alpha", "beta", "gamma"):
        t.add(title)
    return t


def snapshot(t):
    return json.loads(t.to_json())


class LegacyTest(unittest.TestCase):
    def test_basic_flow_and_undo(self):
        t = Tracker()
        self.assertEqual(run_command(t, "add 'Write docs' p=2 tags=B,a"), "added #1")
        self.assertEqual(run_command(t, "add other"), "added #2")
        self.assertEqual(run_command(t, "ls"), "#1 [ ] p2 Write docs @a @b\n#2 [ ] p3 other")
        self.assertEqual(run_command(t, "done #1"), "completed #1")
        self.assertEqual(run_command(t, "summary"), "open: 1, done: 1, blocked: 0")
        self.assertEqual(run_command(t, "undo"), "undid: done #1")
        self.assertEqual(run_command(t, "undo"), "undid: add #2")
        self.assertEqual(run_command(t, "add again"), "added #2")
        self.assertEqual(run_command(t, "show 1"), "#1 Write docs\nstatus: open\npriority: 2\ntags: a, b")
        self.assertEqual(run_command(t, "nope"), "error: unknown command: nope")
        self.assertEqual(run_command(t, "done 9"), "error: no such task: 9")
        self.assertEqual(run_command(t, "undo"), "undid: add #2")
        self.assertEqual(run_command(t, "undo"), "undid: add #1")
        self.assertEqual(run_command(t, "undo"), "error: nothing to undo")

    def test_old_files_load(self):
        v0 = {"tasks": [{"id": 4, "name": "old", "done": True, "prio": 1, "tags": "x, Y"}, {"id": 7, "name": "older"}]}
        t = Tracker.from_json(json.dumps(v0))
        self.assertEqual([x.id for x in t.list_tasks()], [4, 7])
        self.assertEqual(t.get(4).tags, ["x", "y"])
        self.assertEqual(t.get(4).status, "done")
        self.assertEqual(t.get(7).blocked_by, [])
        self.assertEqual(t.add("new").id, 8)
        v1 = {"version": 1, "next_id": 3, "tasks": [
            {"id": 1, "title": "a", "priority": 2, "tags": [], "status": "open", "notes": "n"},
            {"id": 2, "title": "b", "priority": 3, "tags": ["t"], "status": "done", "notes": ""}]}
        t = Tracker.from_json(json.dumps(v1))
        self.assertEqual(t.get(1).notes, "n")
        self.assertEqual(t.get(2).blocked_by, [])
        self.assertEqual(run_command(t, "ls status=done"), "#2 [x] p3 b @t")
        with self.assertRaises(StorageError):
            Tracker.from_json(json.dumps({"version": 3, "next_id": 1, "tasks": []}))
        with self.assertRaises(StorageError):
            Tracker.from_json("[1]")

    def test_remove_and_edit_undo(self):
        t = three()
        t.edit(2, title="  new   title ", priority=1, tags=["Z"])
        t.remove(1)
        self.assertEqual([x.id for x in t.list_tasks()], [2, 3])
        t.undo()
        t.undo()
        self.assertEqual(t.get(2).title, "beta")
        t.redo()
        self.assertEqual(t.get(2).title, "new title")
        with self.assertRaises(ValidationError):
            t.add("  ")


class BlockApiTest(unittest.TestCase):
    def test_block_and_queries(self):
        t = three()
        self.assertIs(t.block(3, 1), t.get(3))
        t.block(3, 2)
        t.block(2, 1)
        self.assertEqual(t.get(3).blocked_by, [1, 2])
        self.assertEqual(t.blockers_of(3), [1, 2])
        self.assertEqual(t.dependants_of(1), [2, 3])
        self.assertEqual(t.dependants_of(3), [])
        self.assertEqual(t.open_blockers(3), [1, 2])
        self.assertEqual([x.id for x in t.ready()], [1])
        with self.assertRaises(NotFound):
            t.block(9, 1)
        with self.assertRaises(NotFound):
            t.block(1, 9)
        with self.assertRaises(NotFound):
            t.blockers_of(9)
        with self.assertRaises(NotFound):
            t.dependants_of(9)

    def test_cycles(self):
        t = three()
        t.block(2, 1)
        t.block(3, 2)
        for a, b in ((1, 1), (1, 2), (1, 3)):
            with self.assertRaises(CycleError) as cm:
                t.block(a, b)
            self.assertEqual(str(cm.exception), f"blocking task {a} by task {b} would create a dependency cycle")
        self.assertEqual(t.blockers_of(1), [])
        t.block(3, 1)  # diamond, not a cycle
        self.assertEqual(t.blockers_of(3), [1, 2])
        self.assertTrue(issubclass(CycleError, Exception))

    def test_unblock(self):
        t = three()
        t.block(2, 1)
        t.unblock(2, 1)
        self.assertEqual(t.get(2).blocked_by, [])
        with self.assertRaises(ValidationError) as cm:
            t.unblock(2, 1)
        self.assertEqual(str(cm.exception), "task 2 is not blocked by task 1")
        with self.assertRaises(NotFound):
            t.unblock(2, 9)

    def test_complete_blocked(self):
        t = three()
        t.block(3, 1)
        t.block(3, 2)
        with self.assertRaises(Blocked) as cm:
            t.complete(3)
        self.assertEqual(cm.exception.blockers, [1, 2])
        self.assertEqual(cm.exception.task_id, 3)
        self.assertEqual(str(cm.exception), "task 3 is blocked by open tasks: 1, 2")
        self.assertEqual(t.get(3).status, "open")
        self.assertEqual(t.undo(), "block #3 by #2")
        t.redo()
        t.complete(1)
        with self.assertRaises(Blocked) as cm:
            t.complete(3)
        self.assertEqual(cm.exception.blockers, [2])
        t.complete(2)
        t.complete(3)
        with self.assertRaises(ValidationError):
            t.complete(3)
        t.reopen(1)  # 3 (done) depends on it, so it is reopened too
        self.assertEqual(t.get(3).status, "open")
        self.assertEqual(t.get(2).status, "done")
        self.assertEqual(t.open_blockers(3), [1])

    def test_ready_and_summary(self):
        t = three()
        t.add("delta", priority=1)
        t.block(1, 2)
        t.block(2, 3)
        self.assertEqual([x.id for x in t.ready()], [4, 3])
        self.assertEqual(t.summary(), {"open": 4, "done": 0, "blocked": 2})
        t.complete(3)
        self.assertEqual([x.id for x in t.ready()], [4, 2])
        self.assertEqual(t.summary(), {"open": 3, "done": 1, "blocked": 1})
        self.assertEqual(list(t.summary()), ["open", "done", "blocked"])

    def test_remove_cleans_dependants(self):
        t = three()
        t.block(2, 1)
        t.block(3, 1)
        t.block(3, 2)
        t.remove(1)
        self.assertEqual(t.get(2).blocked_by, [])
        self.assertEqual(t.get(3).blocked_by, [2])
        t.complete(2)
        t.complete(3)


class UndoTest(unittest.TestCase):
    def test_block_unblock_undo_redo(self):
        t = three()
        base = snapshot(t)
        t.block(2, 1)
        one = snapshot(t)
        t.unblock(2, 1)
        self.assertEqual(t.undo(), "unblock #2 from #1")
        self.assertEqual(snapshot(t), one)
        self.assertEqual(t.undo(), "block #2 by #1")
        self.assertEqual(snapshot(t), base)
        self.assertEqual(t.redo(), "block #2 by #1")
        self.assertEqual(snapshot(t), one)
        self.assertEqual(t.redo(), "unblock #2 from #1")
        self.assertEqual(t.get(2).blocked_by, [])

    def test_remove_undo_restores_dependants(self):
        t = three()
        t.block(2, 1)
        t.block(3, 1)
        before = snapshot(t)
        t.remove(1)
        after = snapshot(t)
        self.assertEqual(t.undo(), "remove #1")
        self.assertEqual(snapshot(t), before)
        self.assertEqual(t.get(2).blocked_by, [1])
        t.redo()
        self.assertEqual(snapshot(t), after)
        t.undo()
        self.assertEqual(t.dependants_of(1), [2, 3])

    def test_noop_and_failed_do_not_journal(self):
        t = three()
        t.block(2, 1)
        t.add("later")
        t.undo()  # the add; redo stack now holds it
        t.block(2, 1)  # no-op
        with self.assertRaises(CycleError):
            t.block(1, 2)
        with self.assertRaises(NotFound):
            t.block(1, 77)
        with self.assertRaises(Blocked):
            t.complete(2)
        self.assertEqual(t.redo(), "add #4")
        self.assertEqual(t.undo(), "add #4")
        self.assertEqual(t.undo(), "block #2 by #1")


class StorageTest(unittest.TestCase):
    def test_roundtrip_v2(self):
        t = three()
        t.block(3, 1)
        t.block(3, 2)
        doc = snapshot(t)
        self.assertEqual(doc["version"], 2)
        self.assertEqual([x["blocked_by"] for x in doc["tasks"]], [[], [], [1, 2]])
        t2 = Tracker.from_json(t.to_json())
        self.assertEqual(t2.blockers_of(3), [1, 2])
        self.assertEqual(snapshot(t2), doc)
        with self.assertRaises(ValidationError):
            t2.undo()
        self.assertEqual(t2.add("n").id, 4)

    def test_bad_dependency_files(self):
        def doc(version, deps):
            tasks = [{"id": i, "title": "t", "priority": 3, "tags": [], "status": "open", "notes": "",
                      "blocked_by": d} for i, d in deps.items()]
            if version < 2:
                for task in tasks:
                    del task["blocked_by"]
            return json.dumps({"version": version, "next_id": 10, "tasks": tasks})

        Tracker.from_json(doc(2, {1: [], 2: [1], 3: [1, 2]}))
        for deps in ({1: [5]}, {1: [1]}, {1: [2], 2: [1]}, {1: [2], 2: [3], 3: [1]}):
            with self.assertRaises(StorageError, msg=str(deps)):
                Tracker.from_json(doc(2, deps))
        # a version 1 file has no dependencies, so it is always fine
        self.assertEqual(Tracker.from_json(doc(1, {1: [], 2: []})).blockers_of(2), [])


class CommandTest(unittest.TestCase):
    def test_block_commands(self):
        t = three()
        self.assertEqual(run_command(t, "block 2 by 1"), "task #2 is now blocked by #1")
        self.assertEqual(run_command(t, "block #2 by #1"), "task #2 is now blocked by #1")
        self.assertEqual(run_command(t, "block 3 by 2"), "task #3 is now blocked by #2")
        self.assertEqual(run_command(t, "block 1 by 3"),
                         "error: blocking task 1 by task 3 would create a dependency cycle")
        self.assertEqual(run_command(t, "block 1 by 9"), "error: no such task: 9")
        self.assertEqual(run_command(t, "block 1 2"), "error: usage: block <id> by <id>")
        self.assertEqual(run_command(t, "block 1 by"), "error: usage: block <id> by <id>")
        self.assertEqual(run_command(t, "unblock 1 by 2"), "error: usage: unblock <id> from <id>")
        self.assertEqual(run_command(t, "done 3"), "error: task 3 is blocked by open tasks: 2")
        self.assertEqual(run_command(t, "unblock 1 from 2"), "error: task 1 is not blocked by task 2")
        self.assertEqual(run_command(t, "unblock 3 from 2"), "task #3 is no longer blocked by #2")
        self.assertEqual(run_command(t, "undo"), "undid: unblock #3 from #2")
        self.assertEqual(run_command(t, "summary"), "open: 3, done: 0, blocked: 2")

    def test_listing_and_show(self):
        t = three()
        t.edit(3, notes="hello")
        run_command(t, "block 3 by 1")
        run_command(t, "block 3 by 2")
        run_command(t, "block 2 by 1")
        self.assertEqual(run_command(t, "ls"),
                         "#1 [ ] p3 alpha\n#2 [ ] p3 beta (blocked by #1)\n#3 [ ] p3 gamma (blocked by #1, #2)")
        self.assertEqual(run_command(t, "ready"), "#1 [ ] p3 alpha")
        run_command(t, "done 1")
        self.assertEqual(run_command(t, "ls status=open"), "#2 [ ] p3 beta\n#3 [ ] p3 gamma (blocked by #2)")
        self.assertEqual(run_command(t, "show 3"),
                         "#3 gamma\nstatus: open\npriority: 3\ntags: -\nblocked by: #1 (done), #2 (open)\nnotes: hello")
        self.assertEqual(run_command(t, "show 1"),
                         "#1 alpha\nstatus: done\npriority: 3\ntags: -\nblocks: #2, #3")
        self.assertEqual(run_command(t, "show 2"),
                         "#2 beta\nstatus: open\npriority: 3\ntags: -\nblocked by: #1 (done)\nblocks: #3")
        run_command(t, "done 2")
        run_command(t, "done 3")
        self.assertEqual(run_command(t, "ready"), "(no tasks)")
        self.assertIn("block", run_command(t, "help"))


class InvariantTest(unittest.TestCase):
    def chain(self):
        t = Tracker()
        for title in "abcde":
            t.add(title)
        t.block(2, 1)
        t.block(3, 2)
        t.block(4, 3)
        t.block(5, 1)
        for i in (1, 2, 3, 5):
            t.complete(i)
        return t  # 1,2,3,5 done; 4 open (blocked by 3, done)

    def test_reopen_cascades_transitively(self):
        t = self.chain()
        t.reopen(2)
        self.assertEqual([x.status for x in (t.get(i) for i in (1, 2, 3, 4, 5))],
                         ["done", "open", "open", "open", "done"])
        t.complete(2)
        t.complete(3)
        t.reopen(1)
        self.assertEqual([t.get(i).status for i in (1, 2, 3, 4, 5)], ["open"] * 5)
        with self.assertRaises(ValidationError):
            t.reopen(1)

    def test_reopen_cascade_is_one_undo_step(self):
        t = self.chain()
        before = snapshot(t)
        self.assertIs(t.reopen(1).id, 1)
        after = snapshot(t)
        self.assertEqual(t.undo(), "reopen #1")
        self.assertEqual(snapshot(t), before)
        self.assertEqual(t.redo(), "reopen #1")
        self.assertEqual(snapshot(t), after)
        t.undo()
        self.assertEqual(t.undo(), "done #5")

    def test_cascade_skips_open_branches_and_commands(self):
        t = self.chain()
        self.assertEqual(run_command(t, "reopen 2"), "reopened #2 (also reopened #3)")
        self.assertEqual(run_command(t, "ls status=open"),
                         "#2 [ ] p3 b (blocked by #1)".replace(" (blocked by #1)", "")
                         + "\n#3 [ ] p3 c (blocked by #2)\n#4 [ ] p3 d (blocked by #3)")
        self.assertEqual(run_command(t, "reopen 1"), "reopened #1 (also reopened #5)")
        self.assertEqual(run_command(t, "reopen 1"), "error: task 1 is already open")
        self.assertEqual(run_command(t, "undo"), "undid: reopen #1")
        self.assertEqual(run_command(t, "done 4"), "error: task 4 is blocked by open tasks: 3")
        t2 = Tracker()
        t2.add("x")
        t2.add("y")
        t2.complete(2)
        self.assertEqual(run_command(t2, "reopen 2"), "reopened #2")

    def test_block_done_by_open(self):
        t = three()
        t.complete(1)
        with self.assertRaises(ValidationError) as cm:
            t.block(1, 2)
        self.assertEqual(str(cm.exception), "task 1 is done but task 2 is open")
        self.assertEqual(t.blockers_of(1), [])
        t.complete(2)
        t.block(1, 2)  # fine: both done
        self.assertEqual(t.blockers_of(1), [2])
        self.assertEqual(run_command(t, "block 3 by 2"), "task #3 is now blocked by #2")
        t.complete(3)
        self.assertEqual(run_command(t, "block 3 by 1"), "task #3 is now blocked by #1")
        t.reopen(2)  # cascades to 1 and 3
        self.assertEqual([t.get(i).status for i in (1, 2, 3)], ["open"] * 3)
        self.assertEqual(run_command(t, "block 1 by 1"),
                         "error: blocking task 1 by task 1 would create a dependency cycle")

    def test_storage_rejects_done_with_open_blocker(self):
        def doc(s1, s2):
            return json.dumps({"version": 2, "next_id": 3, "tasks": [
                {"id": 1, "title": "a", "priority": 3, "tags": [], "status": s1, "notes": "", "blocked_by": []},
                {"id": 2, "title": "b", "priority": 3, "tags": [], "status": s2, "notes": "", "blocked_by": [1]}]})
        Tracker.from_json(doc("done", "done"))
        Tracker.from_json(doc("done", "open"))
        Tracker.from_json(doc("open", "open"))
        with self.assertRaises(StorageError):
            Tracker.from_json(doc("open", "done"))

    def test_plan(self):
        t = Tracker()
        t.add("a", priority=3)   # 1
        t.add("b", priority=1)   # 2
        t.add("c", priority=2)   # 3
        t.add("d", priority=1)   # 4
        t.add("e", priority=5)   # 5
        t.block(2, 1)  # b after a
        t.block(4, 2)  # d after b
        t.block(3, 5)  # c after e
        self.assertEqual([x.id for x in t.plan()], [1, 2, 4, 5, 3])
        t.complete(1)
        self.assertEqual([x.id for x in t.plan()], [2, 4, 5, 3])
        self.assertEqual(run_command(t, "plan"),
                         "1. #2 [ ] p1 b\n2. #4 [ ] p1 d (blocked by #2)\n3. #5 [ ] p5 e\n4. #3 [ ] p2 c (blocked by #5)")
        t.complete(2)
        t.complete(4)
        t.complete(5)
        t.complete(3)
        self.assertEqual(t.plan(), [])
        self.assertEqual(run_command(t, "plan"), "(no tasks)")
        t2 = Tracker()
        for p in (3, 3, 1):
            t2.add("x", priority=p)
        t2.block(3, 1)
        self.assertEqual([x.id for x in t2.plan()], [1, 3, 2])


class CompleteManyTest(unittest.TestCase):
    def setUp(self):
        self.t = Tracker()
        for title in "abcde":
            self.t.add(title)
        self.t.block(2, 1)
        self.t.block(3, 2)
        self.t.block(4, 5)

    def test_order_independent_and_one_undo_step(self):
        t = self.t
        before = snapshot(t)
        done = t.complete_many([3, 1, 2, 3])
        self.assertEqual([x.id for x in done], [1, 2, 3])
        self.assertEqual([t.get(i).status for i in range(1, 6)], ["done", "done", "done", "open", "open"])
        after = snapshot(t)
        self.assertEqual(t.undo(), "done #1, #2, #3")
        self.assertEqual(snapshot(t), before)
        self.assertEqual(t.redo(), "done #1, #2, #3")
        self.assertEqual(snapshot(t), after)

    def test_failures_change_nothing(self):
        t = self.t
        before = snapshot(t)
        with self.assertRaises(Blocked) as cm:
            t.complete_many([4, 1])
        self.assertEqual((cm.exception.task_id, cm.exception.blockers), (4, [5]))
        with self.assertRaises(Blocked) as cm:
            t.complete_many([3, 2])  # 2 is blocked by 1, outside the set; 3 is fine (2 is inside)
        self.assertEqual((cm.exception.task_id, cm.exception.blockers), (2, [1]))
        with self.assertRaises(NotFound):
            t.complete_many([1, 99, 2])
        with self.assertRaises(ValidationError) as cm:
            t.complete_many([])
        self.assertEqual(str(cm.exception), "no tasks given")
        self.assertEqual(snapshot(t), before)
        self.assertEqual(t.undo(), "block #4 by #5")

    def test_check_order(self):
        t = self.t
        t.complete(1)
        with self.assertRaises(ValidationError) as cm:
            t.complete_many([4, 1])  # 1 already done is reported before 4 being blocked
        self.assertEqual(str(cm.exception), "task 1 is already done")
        with self.assertRaises(NotFound):
            t.complete_many([1, 99])  # unknown id comes first
        self.assertEqual([x.id for x in t.complete_many([5])], [5])
        self.assertEqual(t.undo(), "done #5")
        t.complete_many([4, 5])
        self.assertEqual(t.undo(), "done #4, #5")

    def test_commands(self):
        t = self.t
        self.assertEqual(run_command(t, "done 3 #1 2"), "completed #1, #2, #3")
        self.assertEqual(run_command(t, "done 4"), "error: task 4 is blocked by open tasks: 5")
        self.assertEqual(run_command(t, "done 5 4"), "completed #4, #5")
        self.assertEqual(run_command(t, "done 4 1"), "error: task 1 is already done")
        self.assertEqual(run_command(t, "done"), "error: usage: done <id> [<id> ...]")
        self.assertEqual(run_command(t, "done 77"), "error: no such task: 77")
        self.assertEqual(run_command(t, "undo"), "undid: done #4, #5")
        self.assertEqual(run_command(t, "done 4"), "error: task 4 is blocked by open tasks: 5")
        self.assertEqual(run_command(t, "done 5"), "completed #5")


if __name__ == "__main__":
    unittest.main()
