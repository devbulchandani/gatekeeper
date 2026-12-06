#!/bin/bash
set -euo pipefail

cd /testbed

cat > /tmp/gatekeeper_solution.patch <<'GATEKEEPER_SOLUTION_PATCH_EOF'
diff --git a/src/click/_termui_impl.py b/src/click/_termui_impl.py
index fadae94..7b52834 100644
--- a/src/click/_termui_impl.py
+++ b/src/click/_termui_impl.py
@@ -177,6 +177,24 @@ class ProgressBar(t.Generic[V]):
             return self.time_per_iteration * (self.length - self.pos)
         return 0.0
 
+    def format_elapsed(self) -> str:
+        elapsed = int(time.time() - getattr(self, "start", 0.0))
+        seconds = elapsed % 60
+        elapsed //= 60
+        minutes = elapsed % 60
+        elapsed //= 60
+        hours = elapsed % 24
+        days = elapsed // 24
+        if days > 0:
+            return "{d}{day_label} {h:02}:{m:02}:{s:02}".format(
+                d=days,
+                day_label=_("d"),
+                h=hours,
+                m=minutes,
+                s=seconds,
+            )
+        return f"{hours:02}:{minutes:02}:{seconds:02}"
+
     def format_eta(self) -> str:
         if self.eta_known:
             t = int(self.eta)
GATEKEEPER_SOLUTION_PATCH_EOF

git apply --whitespace=nowarn /tmp/gatekeeper_solution.patch
echo "reference solution applied"
