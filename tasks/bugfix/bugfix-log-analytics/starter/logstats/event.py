from dataclasses import dataclass

LEVELS = ("DEBUG", "INFO", "WARN", "ERROR")


@dataclass(frozen=True)
class Event:
    ts: int  # integer seconds
    level: str
    service: str
    message: str
    seq: int  # 0-based index of the line in the input; unique per input
