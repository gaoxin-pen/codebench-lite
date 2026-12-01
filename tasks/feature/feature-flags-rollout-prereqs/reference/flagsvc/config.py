"""Parsing and validation of the configuration document.

Document shape (plain JSON-like dicts, never mutated by this module)::

    {
      "segments": {"staff": [<condition>, ...]},
      "flags": {
        "new-ui": {
          "enabled": true,            # default true
          "off_value": false,         # served when disabled, default None
          "default_value": false,     # served when enabled and no rule matches, default None
          "salt": "new-ui",           # rollout hashing salt, default: the flag key
          "requires": [{"flag": "other", "value": true}],   # prerequisites, see evaluator.py
          "schedule": {"start": 1000, "end": 2000},          # active window, see evaluator.py
          "rules": [{"id": "r1", "when": [<condition>, ...], "serve": true,
                     "rollout": {"percent": 25, "by": "user_id"}},
                    {"id": "r2", "split": {"by": "user_id", "variants": [{"value": "A", "weight": 50}, ...]}}]
        }
      }
    }

A condition is ``{"attr": name, "op": op, "value": v}`` or ``{"segment": name}``.

Convention: every object is validated with ``_check_keys``; an unknown key is a
``ConfigError`` (typos must not be silently ignored).  Parsed objects are
frozen dataclasses so a parsed ``Config`` can be shared safely.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

from .errors import ConfigError

OPS = ("eq", "ne", "in", "not_in", "gt", "ge", "lt", "le", "starts_with", "ends_with")


@dataclass(frozen=True)
class Condition:
    attr: Optional[str] = None
    op: Optional[str] = None
    value: Any = None
    segment: Optional[str] = None


@dataclass(frozen=True)
class Rollout:
    percent: float
    by: str = "user_id"


@dataclass(frozen=True)
class Prerequisite:
    flag: str
    value: Any = True


@dataclass(frozen=True)
class Variant:
    value: Any
    weight: float


@dataclass(frozen=True)
class Split:
    variants: Tuple[Variant, ...]
    by: str = "user_id"


@dataclass(frozen=True)
class Schedule:
    start: Optional[int] = None
    end: Optional[int] = None


@dataclass(frozen=True)
class Rule:
    id: str
    when: Tuple[Condition, ...]
    serve: Any
    rollout: Optional[Rollout] = None
    split: Optional[Split] = None


@dataclass(frozen=True)
class Flag:
    key: str
    enabled: bool
    off_value: Any
    default_value: Any
    rules: Tuple[Rule, ...]
    salt: str = ""
    requires: Tuple[Prerequisite, ...] = ()
    schedule: Optional[Schedule] = None


@dataclass(frozen=True)
class Config:
    flags: Dict[str, Flag]
    segments: Dict[str, Tuple[Condition, ...]]


def _check_keys(where, obj, allowed):
    if not isinstance(obj, dict):
        raise ConfigError(f"{where}: expected an object")
    for key in obj:
        if key not in allowed:
            raise ConfigError(f"{where}: unknown key {key!r}")


def _parse_condition(where, doc, allow_segment):
    _check_keys(where, doc, ("attr", "op", "value", "segment"))
    if "segment" in doc:
        if not allow_segment:
            raise ConfigError(f"{where}: segments cannot reference segments")
        if set(doc) != {"segment"} or not isinstance(doc["segment"], str):
            raise ConfigError(f"{where}: a segment condition has only a string 'segment'")
        return Condition(segment=doc["segment"])
    if not isinstance(doc.get("attr"), str) or not doc["attr"]:
        raise ConfigError(f"{where}: 'attr' must be a non-empty string")
    if doc.get("op") not in OPS:
        raise ConfigError(f"{where}: unknown op {doc.get('op')!r}")
    if "value" not in doc:
        raise ConfigError(f"{where}: missing 'value'")
    if doc["op"] in ("in", "not_in") and not isinstance(doc["value"], list):
        raise ConfigError(f"{where}: op {doc['op']!r} needs a list value")
    return Condition(attr=doc["attr"], op=doc["op"], value=doc["value"])


def _parse_conditions(where, docs, allow_segment):
    if not isinstance(docs, list):
        raise ConfigError(f"{where}: expected a list of conditions")
    return tuple(_parse_condition(f"{where}[{i}]", d, allow_segment) for i, d in enumerate(docs))


def _parse_rule(where, doc, index):
    _check_keys(where, doc, ("id", "when", "serve", "rollout", "split"))
    if ("serve" in doc) == ("split" in doc):
        raise ConfigError(f"{where}: exactly one of 'serve' and 'split' is required")
    rule_id = doc.get("id", f"#{index + 1}")
    if not isinstance(rule_id, str) or not rule_id:
        raise ConfigError(f"{where}: 'id' must be a non-empty string")
    rollout = None
    if "rollout" in doc:
        rdoc = doc["rollout"]
        _check_keys(f"{where}.rollout", rdoc, ("percent", "by"))
        percent = rdoc.get("percent")
        if isinstance(percent, bool) or not isinstance(percent, (int, float)) or not 0 <= percent <= 100:
            raise ConfigError(f"{where}.rollout: 'percent' must be a number from 0 to 100")
        by = rdoc.get("by", "user_id")
        if not isinstance(by, str) or not by:
            raise ConfigError(f"{where}.rollout: 'by' must be a non-empty string")
        rollout = Rollout(percent, by)
    split = None
    if "split" in doc:
        sdoc = doc["split"]
        _check_keys(f"{where}.split", sdoc, ("by", "variants"))
        by = sdoc.get("by", "user_id")
        if not isinstance(by, str) or not by:
            raise ConfigError(f"{where}.split: 'by' must be a non-empty string")
        vdocs = sdoc.get("variants")
        if not isinstance(vdocs, list) or not vdocs:
            raise ConfigError(f"{where}.split: 'variants' must be a non-empty list")
        variants = []
        for j, vd in enumerate(vdocs):
            _check_keys(f"{where}.split.variants[{j}]", vd, ("value", "weight"))
            w = vd.get("weight")
            if "value" not in vd or isinstance(w, bool) or not isinstance(w, (int, float)) or w < 0:
                raise ConfigError(f"{where}.split.variants[{j}]: needs 'value' and a non-negative number 'weight'")
            variants.append(Variant(vd["value"], w))
        if sum(round(v.weight * 100) for v in variants) != 10000:
            raise ConfigError(f"{where}.split: weights must add up to 100")
        split = Split(tuple(variants), by)
    return Rule(rule_id, _parse_conditions(f"{where}.when", doc.get("when", []), True), doc.get("serve"), rollout, split)


def _parse_schedule(where, doc):
    _check_keys(f"{where} schedule", doc, ("start", "end"))
    vals = {}
    for key in ("start", "end"):
        if key in doc:
            v = doc[key]
            if isinstance(v, bool) or not isinstance(v, int):
                raise ConfigError(f"{where} schedule: {key!r} must be an integer")
            vals[key] = v
    if len(vals) == 2 and vals["start"] >= vals["end"]:
        raise ConfigError(f"{where} schedule: 'start' must be before 'end'")
    return Schedule(vals.get("start"), vals.get("end"))


def _parse_requires(where, docs):
    if not isinstance(docs, list):
        raise ConfigError(f"{where}: 'requires' must be a list")
    out = []
    for i, d in enumerate(docs):
        _check_keys(f"{where} requires[{i}]", d, ("flag", "value"))
        if not isinstance(d.get("flag"), str) or not d["flag"]:
            raise ConfigError(f"{where} requires[{i}]: 'flag' must be a non-empty string")
        out.append(Prerequisite(d["flag"], d.get("value", True)))
    return tuple(out)


def _parse_flag(key, doc):
    where = f"flag {key!r}"
    _check_keys(where, doc, ("enabled", "off_value", "default_value", "rules", "salt", "requires", "schedule"))
    enabled = doc.get("enabled", True)
    if not isinstance(enabled, bool):
        raise ConfigError(f"{where}: 'enabled' must be a boolean")
    rules_doc = doc.get("rules", [])
    if not isinstance(rules_doc, list):
        raise ConfigError(f"{where}: 'rules' must be a list")
    rules = tuple(_parse_rule(f"{where} rule {i + 1}", r, i) for i, r in enumerate(rules_doc))
    ids = [r.id for r in rules]
    if len(set(ids)) != len(ids):
        raise ConfigError(f"{where}: duplicate rule id")
    salt = doc.get("salt", key)
    if not isinstance(salt, str):
        raise ConfigError(f"{where}: 'salt' must be a string")
    requires = _parse_requires(where, doc.get("requires", []))
    schedule = _parse_schedule(where, doc["schedule"]) if "schedule" in doc else None
    return Flag(key, enabled, doc.get("off_value"), doc.get("default_value"), rules, salt, requires, schedule)


def _check_prerequisites(flags):
    for flag in flags.values():
        for req in flag.requires:
            if req.flag not in flags:
                raise ConfigError(f"flag {flag.key!r}: unknown prerequisite flag {req.flag!r}")
    state = {}

    def visit(key, path):
        state[key] = 1
        for req in flags[key].requires:
            if state.get(req.flag) == 1:
                raise ConfigError("prerequisite cycle: " + " -> ".join(path + [key, req.flag]))
            if req.flag not in state:
                visit(req.flag, path + [key])
        state[key] = 2

    for key in flags:
        if key not in state:
            visit(key, [])


def parse_config(doc):
    _check_keys("config", doc, ("flags", "segments"))
    segments = {}
    for name, conds in doc.get("segments", {}).items():
        segments[name] = _parse_conditions(f"segment {name!r}", conds, False)
    flags = {}
    for key, fdoc in doc.get("flags", {}).items():
        if not isinstance(key, str) or not key:
            raise ConfigError("flag keys must be non-empty strings")
        flags[key] = _parse_flag(key, fdoc)
    for flag in flags.values():
        for rule in flag.rules:
            for cond in rule.when:
                if cond.segment is not None and cond.segment not in segments:
                    raise ConfigError(f"flag {flag.key!r}: unknown segment {cond.segment!r}")
    _check_prerequisites(flags)
    return Config(flags, segments)
