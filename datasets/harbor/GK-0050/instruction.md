# Add a reset method to ProgressBar to reset its state, position, and start time

You are working in `/testbed`, a checkout of `https://github.com/pallets/click` at commit
`b2e30a175449cfda909ee4fbf4a29a6a071cad53`. Implement the feature described below.

## Requirement

Add a method `reset(self, length: int | None = None) -> None` to the `ProgressBar` class in `src/click/_termui_impl.py`. If a new `length` argument is provided (not `None`), update `self.length` to the new value and reinitialize `self.iter` if appropriate or reset `self.pos = 0`, `self.finished = False`, `self.eta_known = False`, `self.avg = []`, `self._completed_intervals = 0`, `self.start = self.last_eta = time.time()`, and `self.current_item = None`. If `length` is `None`, keep the existing `self.length`. Calling `reset()` must fully restore the progress bar internal state so it can be re-iterated or updated from zero.

## Constraints

- Implement the behaviour above; keep the existing public API and behaviour working.
- Do not modify anything under `tests/` and do not add network access.
- The task lives in `src/click/_termui_impl.py`; keep the change scoped to what is asked.
- The repository's existing test suite must still pass when you are done.
