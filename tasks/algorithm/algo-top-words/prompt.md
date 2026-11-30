Implement `top_words(text, k, stopwords=())` in `topwords.py`.

- Words are maximal runs of ASCII letters and digits (`A-Za-z0-9`); every other character is a separator (so `"don't"` is the two words `don` and `t`). Words are lowercased.
- Words that appear in `stopwords` (an iterable of strings, compared after lowercasing them) are ignored.
- Return a list of `(word, count)` tuples for the `k` most frequent remaining words, ordered by count descending, ties broken by word ascending (plain string order). If fewer than `k` distinct words exist, return all of them. `k == 0` returns `[]`.
- Raise `ValueError` if `k < 0`.
