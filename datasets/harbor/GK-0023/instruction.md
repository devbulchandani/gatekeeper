# Add a custom separator argument to natural_list

You are working in `/testbed`, a checkout of `https://github.com/python-humanize/humanize` at commit
`8faaddc54607624e0acf3bce59f85b400969db24`. Implement the feature described below.

## Requirement

Modify the public function `natural_list` in `src/humanize/lists.py` to accept a new keyword-only or optional parameter `and_word: str = 'and'`. The updated signature must be `natural_list(items: Iterable[Any], and_word: str = 'and') -> str`. When `items` contains an iterable, the conjunction connecting the last two elements when there are two or more items must be `f" {and_word} "` instead of hardcoded `' and '`. If `items` has 1 item, it returns the item string as before. If `items` is empty, it returns `''`. If `and_word` is passed as a custom string (e.g. `'or'` or `'&'`), it must be correctly interpolated into the resulting string separating the final two elements.

## Constraints

- Implement the behaviour above; keep the existing public API and behaviour working.
- Do not modify anything under `tests/` and do not add network access.
- The task lives in `src/humanize/lists.py`; keep the change scoped to what is asked.
- The repository's existing test suite must still pass when you are done.
