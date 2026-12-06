#!/bin/bash
set -euo pipefail

cd /testbed

cat > /tmp/gatekeeper_solution.patch <<'GATEKEEPER_SOLUTION_PATCH_EOF'
diff --git a/src/click/_termui_impl.py b/src/click/_termui_impl.py
index fadae94..214dd7a 100644
--- a/src/click/_termui_impl.py
+++ b/src/click/_termui_impl.py
@@ -177,6 +177,15 @@ class ProgressBar(t.Generic[V]):
             return self.time_per_iteration * (self.length - self.pos)
         return 0.0
 
+    def format_rate(self) -> str:
+        if self.time_per_iteration > 0:
+            rate = 1.0 / self.time_per_iteration
+        else:
+            rate = 0.0
+        if rate == 0.0 or self.pos == 0:
+            return ""
+        return f"{rate:.1f}it/s"
+
     def format_eta(self) -> str:
         if self.eta_known:
             t = int(self.eta)
GATEKEEPER_SOLUTION_PATCH_EOF

git apply --whitespace=nowarn /tmp/gatekeeper_solution.patch
echo "reference solution applied"
