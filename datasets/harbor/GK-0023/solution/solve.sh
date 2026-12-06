#!/bin/bash
set -euo pipefail

cd /testbed

cat > /tmp/gatekeeper_solution.patch <<'GATEKEEPER_SOLUTION_PATCH_EOF'
diff --git a/src/humanize/lists.py b/src/humanize/lists.py
index 36e8ab7..2255b1c 100644
--- a/src/humanize/lists.py
+++ b/src/humanize/lists.py
@@ -10,7 +10,7 @@ if TYPE_CHECKING:
 __all__ = ["natural_list"]
 
 
-def natural_list(items: Iterable[Any]) -> str:
+def natural_list(items: Iterable[Any], and_word: str = "and") -> str:
     """Natural list.
 
     Convert an iterable of items into a human-readable string with commas and 'and'.
@@ -35,6 +35,6 @@ def natural_list(items: Iterable[Any]) -> str:
     if len(item_list) == 1:
         return item_list[0]
     elif len(item_list) == 2:
-        return f"{item_list[0]} and {item_list[1]}"
+        return f"{item_list[0]} {and_word} {item_list[1]}"
     else:
-        return ", ".join(item_list[:-1]) + f" and {item_list[-1]}"
+        return ", ".join(item_list[:-1]) + f" {and_word} {item_list[-1]}"
GATEKEEPER_SOLUTION_PATCH_EOF

git apply --whitespace=nowarn /tmp/gatekeeper_solution.patch
echo "reference solution applied"
