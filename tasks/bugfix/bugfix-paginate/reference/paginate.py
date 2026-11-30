"""Page slicing for list endpoints."""


def paginate(items, page, per_page):
    """Return one page of `items` (any sequence) as a dict.

    Pages are numbered from 1. The result has the keys:

    * "items":       the slice of items on this page (a list)
    * "page":        the requested page number
    * "per_page":    the page size
    * "total_pages": ceil(len(items) / per_page), but at least 1 (an empty
                     sequence has one empty page)
    * "has_prev":    True if a page before this one exists
    * "has_next":    True if a page after this one exists

    Raises ValueError if per_page < 1 or if `page` is outside 1..total_pages.
    """
    if per_page < 1:
        raise ValueError("per_page must be at least 1")
    total_pages = max(1, -(-len(items) // per_page))
    if page < 1 or page > total_pages:
        raise ValueError("page out of range")
    start = (page - 1) * per_page
    return {
        "items": list(items[start:start + per_page]),
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
        "has_prev": page > 1,
        "has_next": page < total_pages,
    }
