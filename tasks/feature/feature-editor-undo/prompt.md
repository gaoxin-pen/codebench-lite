The `doc` package has a `Document` holding text, edited with `insert`, `delete` and `append`. Add undo/redo with grouping. Existing behaviour must keep working.

**Steps.** Every edit that actually changes the text is one undo step. An edit that changes nothing (inserting `""`, or deleting an empty range `start == end`) is still validated as before, but records no step and does not touch the redo history.

- `doc.undo()` reverts the most recent step and returns `True`, or returns `False` if there is nothing to undo. `doc.redo()` re-applies the most recently undone step and returns `True`, or `False` if there is nothing to redo.
- Recording a new step clears the redo history.
- `doc.can_undo` and `doc.can_redo` are boolean properties.
- Undo restores the exact previous text, including after deletions (the deleted text must be remembered), and a redo after an undo reproduces the text from before the undo.

**Groups.** `doc.begin_group()` and `doc.end_group()` bracket several edits so that they undo and redo as a single step. Groups nest; only the outermost pair delimits the step, and all edits made while at least one group is open belong to it. A group that records no edit leaves no step (and leaves the redo history alone). The redo history is cleared when the group records its first edit. `end_group()` with no open group raises the new `GroupError` (a subclass of `DocError`, defined in `doc/errors.py`, importable from `doc`). `undo()` and `redo()` while a group is open also raise `GroupError`. Undoing a group reverts its edits in reverse order.

**History limit.** `Document(text="", max_history=None)`: with an `int >= 1` (bool is not accepted) only the most recent `max_history` undo steps are kept; older ones are forgotten when a step is completed (a group counts as one step, completed at its outermost `end_group()`). Any other value except `None` raises `ValueError`. `None` means unlimited.

Positions and validation (`PositionError`) are unchanged: `insert(pos, text)` needs `0 <= pos <= len(doc.text)`, `delete(start, end)` needs `0 <= start <= end <= len(doc.text)`, where `doc.text` is the current text of the document.
