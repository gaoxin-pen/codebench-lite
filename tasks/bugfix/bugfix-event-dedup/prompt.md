The ingest job uses `dedupe_events` (`dedup.py`) with a 10-second window and we see three problems:

- After calling it, the list we passed in has been re-ordered in place.
- Two deliveries of the same event exactly 10 seconds apart are both kept; with a window of 10 the second should be dropped.
- A steady retry stream (same id at ts 0, 8, 16, 24 with window 10) collapses to a single event, but it should produce events at ts 0, 16 (8 is within 10 of 0 and dropped; 16 is 16 after the last kept event, so it is kept; 24 is within 10 of 16 and dropped).

Fix `dedupe_events` to follow its docstring.
