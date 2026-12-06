#!/bin/bash
set -euo pipefail

cd /testbed

cat > /tmp/gatekeeper_solution.patch <<'GATEKEEPER_SOLUTION_PATCH_EOF'
diff --git a/src/click/_termui_impl.py b/src/click/_termui_impl.py
index fadae94..bbf093e 100644
--- a/src/click/_termui_impl.py
+++ b/src/click/_termui_impl.py
@@ -177,6 +177,24 @@ class ProgressBar(t.Generic[V]):
             return self.time_per_iteration * (self.length - self.pos)
         return 0.0
 
+    def format_duration(self) -> str:
+        t = int(time.time() - self.start)
+        seconds = t % 60
+        t //= 60
+        minutes = t % 60
+        t //= 60
+        hours = t % 24
+        t //= 24
+        if t > 0:
+            return "{d} {h:02}:{m:02}:{s:02}".format(
+                d=f"{t}{_('d')}",
+                h=hours,
+                m=minutes,
+                s=seconds,
+            )
+        else:
+            return f"{hours:02}:{minutes:02}:{seconds:02}"
+
     def format_eta(self) -> str:
         if self.eta_known:
             t = int(self.eta)
GATEKEEPER_SOLUTION_PATCH_EOF

git apply --whitespace=nowarn /tmp/gatekeeper_solution.patch
echo "reference solution applied"
