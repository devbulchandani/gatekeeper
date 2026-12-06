#!/bin/bash
set -euo pipefail

cd /testbed

cat > /tmp/gatekeeper_solution.patch <<'GATEKEEPER_SOLUTION_PATCH_EOF'
diff --git a/src/click/shell_completion.py b/src/click/shell_completion.py
index 468ee77..6e68c43 100644
--- a/src/click/shell_completion.py
+++ b/src/click/shell_completion.py
@@ -241,6 +241,7 @@ class ShellComplete:
     ctx_args: cabc.MutableMapping[str, t.Any]
     prog_name: str
     complete_var: str
+    item_filter: t.Callable[[CompletionItem[t.Any]], bool] | None
 
     def __init__(
         self,
@@ -248,11 +249,13 @@ class ShellComplete:
         ctx_args: cabc.MutableMapping[str, t.Any],
         prog_name: str,
         complete_var: str,
+        item_filter: t.Callable[[CompletionItem[t.Any]], bool] | None = None,
     ) -> None:
         self.cli = cli
         self.ctx_args = ctx_args
         self.prog_name = prog_name
         self.complete_var = complete_var
+        self.item_filter = item_filter
 
     @property
     def func_name(self) -> str:
@@ -301,7 +304,12 @@ class ShellComplete:
         """
         ctx = _resolve_context(self.cli, self.ctx_args, self.prog_name, args)
         obj, incomplete = _resolve_incomplete(ctx, args, incomplete)
-        return obj.shell_complete(ctx, incomplete)
+        completions = obj.shell_complete(ctx, incomplete)
+
+        if self.item_filter is not None:
+            completions = [item for item in completions if self.item_filter(item)]
+
+        return completions
 
     def format_completion(self, item: CompletionItem[str]) -> str:
         """Format a completion item into the form recognized by the
GATEKEEPER_SOLUTION_PATCH_EOF

git apply --whitespace=nowarn /tmp/gatekeeper_solution.patch
echo "reference solution applied"
