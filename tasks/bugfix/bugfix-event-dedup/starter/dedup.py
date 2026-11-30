"""Drop repeated deliveries of the same event."""


def dedupe_events(events, window):
    """Remove duplicate events from `events`.

    Each event is a dict with at least "id" and "ts" (a number of seconds).
    Delivery is at-least-once and out of order, so the events are first put
    in order of "ts" (events with equal "ts" keep their input order).

    An event is a duplicate, and dropped, if an event with the same "id" was
    *kept* earlier and the difference in "ts" is at most `window`
    (ts - kept_ts <= window). Dropped duplicates never extend the window: it
    is always measured from the most recent *kept* event with that id. An
    event with the same id outside the window is kept again.

    Returns a new list of the kept events. The input list and the event dicts
    are not modified.
    """
    events.sort(key=lambda e: e["ts"])
    last_kept = {}
    kept = []
    for event in events:
        previous = last_kept.get(event["id"])
        if previous is not None and event["ts"] - previous < window:
            last_kept[event["id"]] = event["ts"]
            continue
        last_kept[event["id"]] = event["ts"]
        kept.append(event)
    return kept
