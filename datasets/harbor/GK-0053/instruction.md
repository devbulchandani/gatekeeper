# Add format_elapsed method to ProgressBar to format elapsed time

You are working in `/testbed`, a checkout of `https://github.com/pallets/click` at commit
`b2e30a175449cfda909ee4fbf4a29a6a071cad53`. Implement the feature described below.

## Requirement

Add a public method `format_elapsed(self) -> str` to the `ProgressBar` class in `src/click/_termui_impl.py`. The method must calculate elapsed seconds as `time.time() - self.start` (if `self.start` is set, or 0.0 otherwise). It must format the duration into a string representation in the format `HH:MM:SS` for durations under 24 hours, or include days as `{d}d {h:02}:{m:02}:{s:02}` if the duration exceeds 24 hours, matching the formatting conventions used by `format_eta`. The method must return this formatted string without side effects on internal state or rendering.

## Constraints

- Implement the behaviour above; keep the existing public API and behaviour working.
- Do not modify anything under `tests/` and do not add network access.
- The task lives in `src/click/_termui_impl.py`; keep the change scoped to what is asked.
- The repository's existing test suite must still pass when you are done.
