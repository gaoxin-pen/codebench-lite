"""Parsing and validation of the configuration document.

Document shape (plain JSON-like dicts, never mutated by this module)::

    {
      "segments": {"staff": [<condition>, ...]},
      "flags": {
        "new-ui": {
          "enabled": true,            # default true
          "off_value": false,         # served when disabled, default None
          "default_value": false,     # served when enabled and no rule matches, default None
          "rules": [{"id": "r1", "when": [<condition>, ...], "serve": true}]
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
class Rule:
    id: str
    when: Tuple[Condition, ...]
    serve: Any


@dataclass(frozen=True)
class Flag:
    key: str
    enabled: bool
    off_value: Any
    default_value: Any
    rules: Tuple[Rule, ...]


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
    _check_keys(where, doc, ("id", "when", "serve"))
    if "serve" not in doc:
        raise ConfigError(f"{where}: missing 'serve'")
    rule_id = doc.get("id", f"#{index + 1}")
    if not isinstance(rule_id, str) or not rule_id:
        raise ConfigError(f"{where}: 'id' must be a non-empty string")
    return Rule(rule_id, _parse_conditions(f"{where}.when", doc.get("when", []), True), doc["serve"])


def _parse_flag(key, doc):
    where = f"flag {key!r}"
    _check_keys(where, doc, ("enabled", "off_value", "default_value", "rules"))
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
    return Flag(key, enabled, doc.get("off_value"), doc.get("default_value"), rules)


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
    return Config(flags, segments)
