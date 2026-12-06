#!/bin/bash
set -euo pipefail

cd /testbed

cat > /tmp/gatekeeper_solution.patch <<'GATEKEEPER_SOLUTION_PATCH_EOF'
diff --git a/src/click/_termui_impl.py b/src/click/_termui_impl.py
index fadae94..cc2405e 100644
--- a/src/click/_termui_impl.py
+++ b/src/click/_termui_impl.py
@@ -347,6 +347,23 @@ class ProgressBar(t.Generic[V]):
             self.render_progress()
             self._completed_intervals = 0
 
+    def reset(self, length: int | None = None) -> None:
+        if length is not None:
+            self.length = length
+            from operator import length_hint
+            iterable = getattr(self, "_iterable", None)
+            if iterable is not None:
+                self.iter = iter(iterable)
+            else:
+                self.iter = iter(range(length))
+        self.pos = 0
+        self.finished = False
+        self.eta_known = False
+        self.avg = []
+        self._completed_intervals = 0
+        self.start = self.last_eta = time.time()
+        self.current_item = None
+
     def finish(self) -> None:
         self.eta_known = False
         self.current_item = None
GATEKEEPER_SOLUTION_PATCH_EOF

git apply --whitespace=nowarn /tmp/gatekeeper_solution.patch
echo "reference solution applied"
