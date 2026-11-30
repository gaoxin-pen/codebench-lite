"""Build the model prompt and pull files back out of the reply."""

from __future__ import annotations

import re
from pathlib import PurePosixPath

SYSTEM_PROMPT = """You are an expert software engineer solving a self-contained coding task.
Your code will be checked by hidden automated tests, run with Python 3 and only the standard library.

Reply with the complete new content of every file you create or change, using exactly this format for each file:

### FILE: path/to/file.py
```python
<entire file content>
```

Only the files listed as editable are accepted; anything else is ignored. Do not omit parts of a file."""

_HEADER = re.compile(r"^#{2,4}\s*FILE:\s*`?([^\s`]+)`?\s*$", re.M)
_FENCE = re.compile(r"```[^\n`]*\n(.*?)^```", re.S | re.M)


def build_messages(task) -> list:
    parts = [f"# Task: {task.title}", "", task.prompt.strip(), ""]
    starter = task.starter_files()
    if starter:
        parts.append("## Current files")
        for path, text in starter.items():
            parts += [f"### FILE: {path}", "```python" if path.endswith(".py") else "```", text.rstrip("\n"), "```", ""]
    parts.append("## Editable files")
    parts += [f"- {p}" for p in task.editable]
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "\n".join(parts)},
    ]


def _clean_path(raw: str):
    path = raw.strip()
    if path.startswith("./"):
        path = path[2:]
    p = PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts or not path:
        return None
    return p.as_posix()


def extract_files(text: str, editable) -> tuple:
    """Return ({path: content} for editable files, [ignored paths])."""
    files, ignored = {}, []
    headers = list(_HEADER.finditer(text))
    for i, header in enumerate(headers):
        end = headers[i + 1].start() if i + 1 < len(headers) else len(text)
        fence = _FENCE.search(text, header.end(), end)
        path = _clean_path(header.group(1))
        if fence is None or path is None:
            ignored.append(header.group(1))
            continue
        if path in editable:
            files[path] = fence.group(1)
        else:
            ignored.append(path)
    if not headers and len(editable) == 1:
        blocks = _FENCE.findall(text)
        if blocks:
            files[editable[0]] = max(blocks, key=len)
    return files, ignored
