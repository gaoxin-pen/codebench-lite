"""Small helpers for records that carry a list of tags."""


def normalize_tag(tag):
    """Tags are compared case-insensitively and without surrounding spaces."""
    return tag.strip().lower()


def make_record(name, tags=()):
    """Create {"name": name, "tags": [...]}.

    `tags` is an optional iterable of strings. They are normalised with
    `normalize_tag`, empty tags are dropped and duplicates are removed while
    keeping the first-seen order. The caller's `tags` argument is never
    modified, and separate records never share their tag lists.
    """
    record = {"name": name, "tags": []}
    add_tags(record, tags)
    return record


def add_tags(record, new_tags):
    """Add `new_tags` to `record["tags"]` using the same rules as make_record.

    Returns the record.
    """
    seen = set(record["tags"])
    for tag in new_tags:
        tag = normalize_tag(tag)
        if tag and tag not in seen:
            record["tags"].append(tag)
            seen.add(tag)
    return record


def remove_tag(record, tag):
    """Remove a tag (matched after normalisation). Missing tags are ignored."""
    tag = normalize_tag(tag)
    if tag in record["tags"]:
        record["tags"].remove(tag)
    return record
