import re
from collections import Counter


def top_words(text, k, stopwords=()):
    if k < 0:
        raise ValueError("k must be >= 0")
    stop = {s.lower() for s in stopwords}
    counts = Counter(w for w in re.findall(r"[A-Za-z0-9]+", text.lower()) if w not in stop)
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return ranked[:k]
