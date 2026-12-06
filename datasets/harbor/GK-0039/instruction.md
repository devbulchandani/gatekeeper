# Add duration formatting helper property/method to ProgressBar

You are working in `/testbed`, a checkout of `https://github.com/pallets/click` at commit
`b2e30a175449cfda909ee4fbf4a29a6a071cad53`. Implement the feature described below.

## Requirement

Add a method `format_duration(self) -> str` to the `ProgressBar` class in `src/click/_termui_impl.py`. The method must calculate the elapsed time as `time.time() - self.start` and format it using the exact same formatting rules as `format_eta` (i.e. returning `{d}d {h:02}:{m:02}:{s:02}` if days > 0, or `{h:02}:{m:02}:{s:02}` otherwise, using `_("d")` for the day label). It must not modify `self.start` or alter existing ETA calculation behavior.

## Constraints

- Implement the behaviour above; keep the existing public API and behaviour working.
- Do not modify anything under `tests/` and do not add network access.
- The task lives in `src/click/_termui_impl.py`; keep the change scoped to what is asked.
- The repository's existing test suite must still pass when you are done.
