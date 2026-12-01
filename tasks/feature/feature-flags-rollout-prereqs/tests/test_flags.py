import copy
import hashlib
import unittest

from flagsvc import ConfigError, Context, Decision, FlagService, UnknownFlag


def bucket(salt, value):
    return int(hashlib.sha256(f"{salt}:{value}".encode("utf-8")).hexdigest()[:8], 16) % 10000


def users_with(salt, pred, n=1, start=0):
    out = []
    i = start
    while len(out) < n:
        u = f"user-{i}"
        if pred(bucket(salt, u)):
            out.append(u)
        i += 1
    return out


BASE = {
    "segments": {"staff": [{"attr": "email", "op": "ends_with", "value": "@corp.com"}]},
    "flags": {
        "new-ui": {
            "enabled": True, "off_value": False, "default_value": False,
            "rules": [
                {"id": "staff", "when": [{"segment": "staff"}], "serve": True},
                {"id": "de", "when": [{"attr": "country", "op": "in", "value": ["DE", "AT"]}], "serve": "de"},
            ],
        },
        "kill": {"enabled": False, "off_value": "off!", "default_value": "on"},
    },
}


class LegacyTest(unittest.TestCase):
    def test_rules_and_reasons(self):
        s = FlagService(BASE)
        d = s.evaluate("new-ui", Context("u1", email="a@corp.com", country="DE"))
        self.assertEqual((d.value, d.reason, d.rule_id), (True, "rule:staff", "staff"))
        self.assertIsNone(d.bucket)
        d = s.evaluate("new-ui", Context("u1", country="AT"))
        self.assertEqual((d.value, d.reason), ("de", "rule:de"))
        d = s.evaluate("new-ui", Context("u1", country="FR"))
        self.assertEqual((d.value, d.reason, d.rule_id), (False, "default", None))
        d = s.evaluate("kill", Context())
        self.assertEqual((d.value, d.reason), ("off!", "off"))
        self.assertEqual(s.explain("kill", Context()), "kill -> 'off!' (off)")
        self.assertEqual(s.value("nope", Context(), "dflt"), "dflt")
        with self.assertRaises(UnknownFlag):
            s.evaluate("nope", Context())

    def test_stats_audit_all(self):
        s = FlagService(BASE)
        ctx = Context("u", country="DE")
        s.evaluate("new-ui", ctx)
        s.value("new-ui", ctx)
        res = s.evaluate_all(ctx)
        self.assertEqual(list(res), ["kill", "new-ui"])
        self.assertEqual(s.stats(), {"new-ui": {"rule:de": 3}, "kill": {"off": 1}})
        self.assertEqual([e["flag"] for e in s.recent(2)], ["kill", "new-ui"])
        s.reset_stats()
        self.assertEqual(s.stats(), {})

    def test_config_errors_and_reload(self):
        for bad in [
            {"flagz": {}},
            {"flags": {"a": {"enabld": True}}},
            {"flags": {"a": {"rules": [{"serve": 1, "when": [{"attr": "x", "op": "nope", "value": 1}]}]}}},
            {"flags": {"a": {"rules": [{"serve": 1, "when": [{"segment": "ghost"}]}]}}},
            {"flags": {"a": {"rules": [{"id": "r", "serve": 1}, {"id": "r", "serve": 2}]}}},
        ]:
            with self.assertRaises(ConfigError, msg=str(bad)):
                FlagService(bad)
        s = FlagService(BASE)
        s.evaluate("kill", Context())
        with self.assertRaises(ConfigError):
            s.reload({"flags": {"x": {"enabled": "yes"}}})
        self.assertEqual(s.keys(), ["kill", "new-ui"])
        diff = s.reload({"flags": {"kill": {"enabled": False, "off_value": "off!", "default_value": "on"},
                                    "fresh": {}}, "segments": {}})
        self.assertEqual(diff, {"added": ["fresh"], "removed": ["new-ui"], "changed": [], "affected": ["fresh"]})
        self.assertEqual(s.stats(), {"kill": {"off": 1}})

    def test_config_not_mutated(self):
        doc = copy.deepcopy(BASE)
        FlagService(doc).evaluate("new-ui", Context("a"))
        self.assertEqual(doc, BASE)


def rollout_doc(percent, **extra):
    rule = {"id": "r", "serve": "new", "rollout": {"percent": percent}}
    rule.update(extra)
    return {"flags": {"exp": {"default_value": "old", "rules": [rule]}}}


class RolloutTest(unittest.TestCase):
    def test_bucket_and_threshold(self):
        s = FlagService(rollout_doc(25))
        ins = users_with("exp", lambda b: b < 2500, 3)
        outs = users_with("exp", lambda b: b >= 2500, 3)
        for u in ins:
            d = s.evaluate("exp", Context(u))
            self.assertEqual((d.value, d.reason, d.rule_id, d.bucket), ("new", "rule:r", "r", bucket("exp", u)))
        for u in outs:
            d = s.evaluate("exp", Context(u))
            self.assertEqual((d.value, d.reason, d.bucket), ("old", "default", None))
        u = ins[0]
        self.assertEqual(s.explain("exp", Context(u)), f"exp -> 'new' (rule:r) bucket={bucket('exp', u)}")
        self.assertEqual(s.explain("exp", Context(outs[0])), "exp -> 'old' (default)")

    def test_edges_and_fractions(self):
        everyone = ["a", "b", "c", "dd", "42"]
        s0, s100 = FlagService(rollout_doc(0)), FlagService(rollout_doc(100))
        for u in everyone:
            self.assertEqual(s0.value("exp", Context(u)), "old")
            self.assertEqual(s100.value("exp", Context(u)), "new")
        self.assertEqual(s100.value("exp", Context()), "old")  # missing attribute
        self.assertEqual(s100.value("exp", Context(country="DE")), "old")
        # 0.05 percent -> threshold 5 of 10000
        u_in = users_with("exp", lambda b: b < 5, 1, start=0)
        u_out = users_with("exp", lambda b: 5 <= b < 20, 1)
        s = FlagService(rollout_doc(0.05))
        self.assertEqual(s.value("exp", Context(u_in[0])), "new")
        self.assertEqual(s.value("exp", Context(u_out[0])), "old")
        # int user ids are hashed through str()
        self.assertEqual(s100.evaluate("exp", Context(12345)).bucket, bucket("exp", "12345"))

    def test_by_attribute_and_salt(self):
        doc = rollout_doc(50)
        doc["flags"]["exp"]["rules"][0]["rollout"]["by"] = "org"
        doc["flags"]["exp"]["salt"] = "pepper"
        s = FlagService(doc)
        d = s.evaluate("exp", Context("ignored", org="acme"))
        self.assertEqual(d.bucket, bucket("pepper", "acme"))
        self.assertEqual(d.value, "new" if d.bucket < 5000 else "old")
        self.assertEqual(s.value("exp", Context("acme")), "old")  # no org attribute

    def test_monotonic_and_sticky(self):
        users = [f"u{i}" for i in range(300)]
        sets = {}
        for p in (10, 30, 70):
            s = FlagService(rollout_doc(p))
            sets[p] = {u for u in users if s.value("exp", Context(u)) == "new"}
        self.assertLess(sets[10], sets[30])
        self.assertLess(sets[30], sets[70])
        self.assertTrue(10 < len(sets[30]) < 150)

    def test_conditions_and_fallthrough(self):
        doc = {"flags": {"f": {"default_value": "d", "rules": [
            {"id": "a", "when": [{"attr": "country", "op": "eq", "value": "DE"}], "serve": "A",
             "rollout": {"percent": 50}},
            {"id": "b", "when": [{"attr": "country", "op": "eq", "value": "DE"}], "serve": "B"},
        ]}}}
        s = FlagService(doc)
        u_in = users_with("f", lambda b: b < 5000)[0]
        u_out = users_with("f", lambda b: b >= 5000)[0]
        self.assertEqual(s.evaluate("f", Context(u_in, country="DE")).reason, "rule:a")
        d = s.evaluate("f", Context(u_out, country="DE"))
        self.assertEqual((d.value, d.reason, d.bucket), ("B", "rule:b", None))  # falls through to rule b
        d = s.evaluate("f", Context(u_in, country="FR"))
        self.assertEqual((d.value, d.reason), ("d", "default"))

    def test_rollout_config_errors(self):
        for rollout in [{"percent": -1}, {"percent": 100.5}, {"percent": "10"}, {"percent": True}, {},
                        {"percent": 5, "by": ""}, {"percent": 5, "by": 3}, {"percent": 5, "extra": 1}, 10]:
            doc = {"flags": {"f": {"rules": [{"serve": 1, "rollout": rollout}]}}}
            with self.assertRaises(ConfigError, msg=str(rollout)):
                FlagService(doc)
        for salt in (5, None):
            with self.assertRaises(ConfigError):
                FlagService({"flags": {"f": {"salt": salt}}})
        FlagService({"flags": {"f": {"rules": [{"serve": 1, "rollout": {"percent": 0}}, {"serve": 2, "rollout": {"percent": 100.0, "by": "x"}}]}}})


def prereq_doc():
    return {"flags": {
        "base": {"default_value": False, "rules": [
            {"id": "beta", "when": [{"attr": "beta", "op": "eq", "value": True}], "serve": True}]},
        "mid": {"off_value": "mid-off", "default_value": "mid-on", "requires": [{"flag": "base"}]},
        "top": {"off_value": "top-off", "default_value": "top-on",
                "requires": [{"flag": "mid", "value": "mid-on"}, {"flag": "base", "value": True}],
                "rules": [{"id": "x", "when": [{"attr": "vip", "op": "eq", "value": True}], "serve": "vip"}]},
    }}


class PrerequisiteTest(unittest.TestCase):
    def test_chain(self):
        s = FlagService(prereq_doc())
        ok = Context("u", beta=True, vip=True)
        self.assertEqual(s.value("top", ok), "vip")
        self.assertEqual(s.value("mid", ok), "mid-on")
        no = Context("u", vip=True)
        d = s.evaluate("mid", no)
        self.assertEqual((d.value, d.reason, d.rule_id, d.bucket), ("mid-off", "prerequisite:base", None, None))
        d = s.evaluate("top", no)  # mid is evaluated completely: it fails on base, serving 'mid-off'
        self.assertEqual((d.value, d.reason), ("top-off", "prerequisite:mid"))
        self.assertEqual(s.explain("top", no), "top -> 'top-off' (prerequisite:mid)")
        d = s.evaluate("top", Context("u", beta=True))
        self.assertEqual((d.value, d.reason), ("top-on", "default"))

    def test_off_wins_and_order(self):
        doc = prereq_doc()
        doc["flags"]["mid"]["enabled"] = False
        s = FlagService(doc)
        self.assertEqual(s.evaluate("mid", Context(beta=True)).reason, "off")
        d = s.evaluate("top", Context(beta=True))
        self.assertEqual((d.value, d.reason), ("top-off", "prerequisite:mid"))
        doc = {"flags": {"a": {"default_value": 1}, "b": {"default_value": 2},
                         "c": {"off_value": "x", "requires": [{"flag": "b", "value": 9}, {"flag": "a", "value": 9}]}}}
        self.assertEqual(FlagService(doc).evaluate("c", Context()).reason, "prerequisite:b")

    def test_value_comparison_and_rollout_prereq(self):
        doc = {"flags": {
            "exp": {"default_value": "old", "rules": [{"id": "r", "serve": "new", "rollout": {"percent": 40}}]},
            "dep": {"off_value": "no", "default_value": "yes", "requires": [{"flag": "exp", "value": "new"}]},
        }}
        s = FlagService(doc)
        u_in = users_with("exp", lambda b: b < 4000)[0]
        u_out = users_with("exp", lambda b: b >= 4000)[0]
        self.assertEqual(s.value("dep", Context(u_in)), "yes")
        self.assertEqual(s.evaluate("dep", Context(u_out)).reason, "prerequisite:exp")
        d = s.evaluate("dep", Context(u_in))
        self.assertEqual((d.reason, d.bucket), ("default", None))

    def test_internal_evaluations_not_counted(self):
        s = FlagService(prereq_doc())
        ctx = Context("u", beta=True, vip=True)
        s.evaluate("top", ctx)
        self.assertEqual(s.stats(), {"top": {"rule:x": 1}})
        self.assertEqual([e["flag"] for e in s.recent()], ["top"])
        s.value("mid", Context("u"))
        self.assertEqual(s.stats()["mid"], {"prerequisite:base": 1})
        res = s.evaluate_all(ctx)
        self.assertEqual(list(res), ["base", "mid", "top"])
        self.assertEqual(s.stats(), {"top": {"rule:x": 2}, "mid": {"prerequisite:base": 1, "default": 1},
                                     "base": {"rule:beta": 1}})
        self.assertEqual(len(s.recent(100)), 1 + 1 + 3)

    def test_validation(self):
        bad_docs = [
            {"flags": {"a": {"requires": [{"flag": "ghost"}]}}},
            {"flags": {"a": {"requires": [{"flag": "a"}]}}},
            {"flags": {"a": {"requires": [{"flag": "b"}]}, "b": {"requires": [{"flag": "a"}]}}},
            {"flags": {"a": {"requires": [{"flag": "b"}]}, "b": {"requires": [{"flag": "c"}]},
                       "c": {"requires": [{"flag": "a", "value": 1}]}}},
            {"flags": {"a": {"requires": {"flag": "b"}}, "b": {}}},
            {"flags": {"a": {"requires": [{"flag": ""}]}}},
            {"flags": {"a": {"requires": [{"flag": "b", "val": 1}]}, "b": {}}},
            {"flags": {"a": {"requires": [{"value": 1}]}}},
        ]
        for doc in bad_docs:
            with self.assertRaises(ConfigError, msg=str(doc)):
                FlagService(doc)
        FlagService({"flags": {"a": {"requires": [{"flag": "b"}, {"flag": "c"}]},
                               "b": {"requires": [{"flag": "d"}]}, "c": {"requires": [{"flag": "d"}]}, "d": {}}})
        s = FlagService(prereq_doc())
        with self.assertRaises(ConfigError):
            s.reload({"flags": {"a": {"requires": [{"flag": "a"}]}}})
        self.assertEqual(s.keys(), ["base", "mid", "top"])

    def test_reload_diff_sees_new_parts(self):
        s = FlagService(prereq_doc())
        doc = prereq_doc()
        doc["flags"]["mid"]["requires"] = []
        doc["flags"]["base"]["salt"] = "other"
        doc["flags"]["top"]["rules"][0]["rollout"] = {"percent": 10}
        self.assertEqual(s.reload(doc), {"added": [], "removed": [], "changed": ["base", "mid", "top"],
                                                "affected": ["base", "mid", "top"]})
        self.assertEqual(s.reload(copy.deepcopy(doc)), {"added": [], "removed": [], "changed": [], "affected": []})
        self.assertEqual(s.value("mid", Context()), "mid-on")


def split_doc(**flag_extra):
    flag = {"default_value": "dflt", "rules": [
        {"id": "ab", "when": [{"attr": "country", "op": "ne", "value": "XX"}],
         "split": {"variants": [{"value": "A", "weight": 20}, {"value": "B", "weight": 0},
                                {"value": "C", "weight": 30.5}, {"value": "D", "weight": 49.5}]}}]}
    flag.update(flag_extra)
    return {"flags": {"exp": flag}}


def point(user, rule="ab", salt="exp"):
    return bucket(f"{salt}:{rule}", user)


class SplitTest(unittest.TestCase):
    def test_variant_selection(self):
        s = FlagService(split_doc())
        seen = {}
        for i in range(400):
            u = f"s{i}"
            d = s.evaluate("exp", Context(u, country="DE"))
            p = point(u)
            want = ("A", 0) if p < 2000 else ("C", 2) if p < 5050 else ("D", 3)
            self.assertEqual((d.value, d.variant), want, u)
            self.assertEqual((d.reason, d.rule_id, d.bucket), ("rule:ab", "ab", None))
            seen[d.value] = seen.get(d.value, 0) + 1
        self.assertEqual(set(seen), {"A", "C", "D"})

    def test_boundaries_missing_attr_and_explain(self):
        s = FlagService(split_doc())
        d = s.evaluate("exp", Context(country="DE"))  # no user_id
        self.assertEqual((d.value, d.reason, d.variant), ("dflt", "default", None))
        d = s.evaluate("exp", Context("q", country="XX"))
        self.assertEqual(d.reason, "default")
        user = users_with("exp:ab", lambda b: b >= 5050)[0]
        self.assertEqual(s.explain("exp", Context(user, country="DE")), "exp -> 'D' (rule:ab) variant=3")

    def test_split_with_rollout_and_salt(self):
        doc = split_doc(salt="pep")
        doc["flags"]["exp"]["rules"][0]["rollout"] = {"percent": 50}
        s = FlagService(doc)
        for i in range(120):
            u = f"w{i}"
            d = s.evaluate("exp", Context(u, country="DE"))
            rb = bucket("pep", u)
            if rb >= 5000:
                self.assertEqual((d.reason, d.variant, d.bucket), ("default", None, None))
            else:
                p = point(u, salt="pep")
                self.assertEqual(d.bucket, rb)
                self.assertEqual(d.variant, 0 if p < 2000 else 2 if p < 5050 else 3)
        u = users_with("pep", lambda b: b < 5000)[0]
        d = s.evaluate("exp", Context(u, country="DE"))
        self.assertEqual(s.explain("exp", Context(u, country="DE")),
                         f"exp -> {d.value!r} (rule:ab) bucket={d.bucket} variant={d.variant}")

    def test_split_config_errors(self):
        def rule(**kw):
            return {"flags": {"f": {"rules": [dict({"id": "r"}, **kw)]}}}
        V = [{"value": 1, "weight": 60}, {"value": 2, "weight": 40}]
        FlagService(rule(split={"variants": V}))
        FlagService(rule(split={"by": "org", "variants": [{"value": None, "weight": 100}]}))
        for bad in [rule(), rule(serve=1, split={"variants": V}), rule(split={}), rule(split={"variants": []}),
                    rule(split={"variants": [{"value": 1, "weight": 99}]}),
                    rule(split={"variants": [{"value": 1, "weight": 60}, {"value": 2, "weight": 41}]}),
                    rule(split={"variants": [{"value": 1, "weight": 110}, {"value": 2, "weight": -10}]}),
                    rule(split={"variants": [{"weight": 100}]}),
                    rule(split={"variants": [{"value": 1, "weight": "100"}]}),
                    rule(split={"variants": [{"value": 1, "weight": True}]}),
                    rule(split={"variants": V, "by": ""}),
                    rule(split={"variants": V, "x": 1}),
                    rule(split={"variants": [{"value": 1, "weight": 100, "label": "x"}]}),
                    rule(split=V)]:
            with self.assertRaises(ConfigError, msg=str(bad)):
                FlagService(bad)


def sched_doc():
    return {"flags": {
        "launch": {"off_value": "closed", "default_value": "open", "schedule": {"start": 100, "end": 200}},
        "after": {"off_value": "no", "default_value": "yes", "schedule": {"start": 150}},
        "before": {"off_value": "no", "default_value": "yes", "schedule": {"end": 150}},
        "dep": {"off_value": "dep-off", "default_value": "dep-on", "requires": [{"flag": "launch", "value": "open"}]},
        "disabled": {"enabled": False, "off_value": "dis", "schedule": {"start": 1}},
        "plain": {"default_value": 1},
    }}


class ScheduleTest(unittest.TestCase):
    def test_window(self):
        s = FlagService(sched_doc())
        ctx = Context("u")
        for now, want in [(99, "closed"), (100, "open"), (199, "open"), (200, "closed"), (10**9, "closed")]:
            self.assertEqual(s.value("launch", ctx, now=now), want, now)
        self.assertEqual([s.value("after", ctx, now=n) for n in (149, 150, 10**9)], ["no", "yes", "yes"])
        self.assertEqual([s.value("before", ctx, now=n) for n in (-5, 149, 150)], ["yes", "yes", "no"])
        d = s.evaluate("launch", ctx, now=50)
        self.assertEqual((d.reason, d.value, d.rule_id, d.bucket, d.variant), ("schedule", "closed", None, None, None))
        self.assertEqual(s.explain("launch", ctx, now=50), "launch -> 'closed' (schedule)")
        self.assertEqual(s.explain("launch", ctx, now=150), "launch -> 'open' (default)")

    def test_now_none_ignores_schedule(self):
        s = FlagService(sched_doc())
        self.assertEqual(s.evaluate("launch", Context()).reason, "default")
        self.assertEqual(s.evaluate("launch", Context(), now=None).reason, "default")
        self.assertEqual(s.value("plain", Context(), now=5), 1)

    def test_disabled_beats_schedule_and_prereqs_get_now(self):
        s = FlagService(sched_doc())
        self.assertEqual(s.evaluate("disabled", Context(), now=0).reason, "off")
        d = s.evaluate("dep", Context(), now=10)
        self.assertEqual((d.value, d.reason), ("dep-off", "prerequisite:launch"))
        self.assertEqual(s.evaluate("dep", Context(), now=120).reason, "default")
        self.assertEqual(s.evaluate("dep", Context()).reason, "default")  # now=None everywhere
        res = s.evaluate_all(Context(), now=10)
        self.assertEqual(res["launch"].reason, "schedule")
        self.assertEqual(res["dep"].reason, "prerequisite:launch")
        self.assertEqual(res["after"].reason, "schedule")
        self.assertEqual(res["plain"].reason, "default")
        self.assertEqual(s.stats()["launch"], {"schedule": 1})  # prerequisite evaluations still not counted

    def test_schedule_config_errors(self):
        for sched in [{"start": 5, "end": 5}, {"start": 9, "end": 3}, {"start": "1"}, {"start": 1.5}, {"end": True},
                      {"begin": 1}, 5, [1, 2]]:
            with self.assertRaises(ConfigError, msg=str(sched)):
                FlagService({"flags": {"f": {"schedule": sched}}})
        FlagService({"flags": {"f": {"schedule": {}}, "g": {"schedule": {"start": -5}}}})

    def test_reload_diff_sees_schedule_and_split(self):
        s = FlagService(sched_doc())
        doc = sched_doc()
        doc["flags"]["launch"]["schedule"] = {"start": 100, "end": 300}
        doc["flags"]["plain"]["rules"] = [{"id": "q", "split": {"variants": [{"value": 1, "weight": 100}]}}]
        self.assertEqual(s.reload(doc), {"added": [], "removed": [], "changed": ["launch", "plain"],
                                                "affected": ["dep", "launch", "plain"]})


def affected_doc():
    return {
        "segments": {"vip": [{"attr": "tier", "op": "eq", "value": "gold"}],
                     "eu": [{"attr": "country", "op": "in", "value": ["DE", "FR"]}]},
        "flags": {
            "a": {"default_value": 1, "rules": [{"id": "r", "when": [{"segment": "vip"}], "serve": 2}]},
            "b": {"default_value": 1, "requires": [{"flag": "a", "value": 2}]},
            "c": {"default_value": 1, "requires": [{"flag": "b"}]},
            "d": {"default_value": 1, "rules": [{"id": "r", "when": [{"segment": "eu"}], "serve": 2}]},
            "e": {"default_value": 1, "requires": [{"flag": "d"}, {"flag": "z"}]},
            "f": {"default_value": 1},
            "z": {"default_value": 1},
        },
    }


class AffectedTest(unittest.TestCase):
    def reload(self, mutate):
        s = FlagService(affected_doc())
        doc = affected_doc()
        mutate(doc)
        return s.reload(doc)

    def test_segment_change_propagates_through_requires(self):
        def m(doc):
            doc["segments"]["vip"] = [{"attr": "tier", "op": "in", "value": ["gold", "silver"]}]
        diff = self.reload(m)
        self.assertEqual(diff, {"added": [], "removed": [], "changed": [], "affected": ["a", "b", "c"]})

    def test_flag_change_propagates_to_dependants_only(self):
        diff = self.reload(lambda doc: doc["flags"]["z"].update(default_value=5))
        self.assertEqual(diff["changed"], ["z"])
        self.assertEqual(diff["affected"], ["e", "z"])
        diff = self.reload(lambda doc: doc["flags"]["a"].update(salt="s"))
        self.assertEqual((diff["changed"], diff["affected"]), (["a"], ["a", "b", "c"]))

    def test_added_removed_and_segments(self):
        def m(doc):
            doc["segments"]["new"] = [{"attr": "x", "op": "eq", "value": 1}]  # unused segment: nobody affected
            doc["flags"]["g"] = {"requires": [{"flag": "c"}]}
        diff = self.reload(m)
        self.assertEqual(diff, {"added": ["g"], "removed": [], "changed": [], "affected": ["g"]})

        def m2(doc):
            del doc["segments"]["eu"]
            del doc["flags"]["d"]
            doc["flags"]["e"]["requires"] = [{"flag": "z"}]
        diff = self.reload(m2)
        self.assertEqual(diff, {"added": [], "removed": ["d"], "changed": ["e"], "affected": ["e"]})

    def test_segment_removed_but_still_referenced_is_an_error_and_keeps_state(self):
        s = FlagService(affected_doc())
        doc = affected_doc()
        del doc["segments"]["vip"]
        with self.assertRaises(ConfigError):
            s.reload(doc)
        self.assertEqual(s.keys(), ["a", "b", "c", "d", "e", "f", "z"])
        self.assertEqual(s.reload(affected_doc()), {"added": [], "removed": [], "changed": [], "affected": []})


if __name__ == "__main__":
    unittest.main()
