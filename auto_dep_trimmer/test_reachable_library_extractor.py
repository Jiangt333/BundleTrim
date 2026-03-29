import json
import os
import tempfile
import unittest

from reachable_library_extractor import (
    extract_reachable_library_context,
    extract_reachable_library_context_cached,
)


class TestReachableLibraryExtractor(unittest.TestCase):
    def test_recursive_extract_and_dynamic_calls(self):
        with tempfile.TemporaryDirectory() as td:
            lib = os.path.join(td, "mylib")
            os.makedirs(lib, exist_ok=True)
            with open(os.path.join(lib, "__init__.py"), "w", encoding="utf-8") as f:
                f.write("from .a import top\n")
            with open(os.path.join(lib, "a.py"), "w", encoding="utf-8") as f:
                f.write(
                    "from .b import child\n"
                    "def top(x):\n"
                    "    return child(x)\n"
                )
            with open(os.path.join(lib, "b.py"), "w", encoding="utf-8") as f:
                f.write(
                    "def child(x):\n"
                    "    fn = getattr(str, 'upper')\n"
                    "    return fn(str(x))\n"
                )
            with open(os.path.join(td, "lambda.py"), "w", encoding="utf-8") as f:
                f.write(
                    "from mylib import top\n"
                    "def handler(event, context=None):\n"
                    "    return top(event.get('v', 0))\n"
                )
            payload = extract_reachable_library_context(
                project_root=td,
                business_file=os.path.join(td, "lambda.py"),
                max_depth=5,
                exclude_modules=["builtins", "sys"],
                include_stdlib=False,
                library_paths=[lib],
            )
            self.assertIn("business", payload)
            self.assertIn("numbered_code", payload["business"])
            libs = payload.get("libraries") or []
            self.assertTrue(libs)
            funcs = {x.get("function") for x in libs if isinstance(x, dict)}
            self.assertTrue(any("top" in str(s) for s in funcs))
            self.assertTrue(any("child" in str(s) for s in funcs))
            dyn = payload.get("dynamic_calls") or []
            self.assertTrue(any("getattr" in str(x.get("expression", "")) for x in dyn if isinstance(x, dict)))
            abr = payload.get("ast_branches") or {}
            self.assertIn("business_branches", abr)
            self.assertIn("reachable_library_function_branches_recursive", abr)

    def test_cache_hit_and_fingerprint_meta(self):
        with tempfile.TemporaryDirectory() as td:
            lib = os.path.join(td, "mylib")
            os.makedirs(lib, exist_ok=True)
            with open(os.path.join(lib, "__init__.py"), "w", encoding="utf-8") as f:
                f.write("def top(x):\n    return x\n")
            lam = os.path.join(td, "lambda.py")
            with open(lam, "w", encoding="utf-8") as f:
                f.write(
                    "from mylib import top\n"
                    "def handler(event, context=None):\n"
                    "    return top(event.get('v', 0))\n"
                )
            out = os.path.join(td, "reachable_library_context.json")
            p1 = extract_reachable_library_context_cached(
                project_root=td,
                business_file=lam,
                entry_function="handler",
                max_depth=3,
                exclude_modules=["builtins", "sys"],
                include_stdlib=False,
                library_paths=[lib],
                cache_path=out,
                use_cache=True,
            )
            self.assertEqual((p1.get("meta") or {}).get("cache_status"), "miss")
            p2 = extract_reachable_library_context_cached(
                project_root=td,
                business_file=lam,
                entry_function="handler",
                max_depth=3,
                exclude_modules=["builtins", "sys"],
                include_stdlib=False,
                library_paths=[lib],
                cache_path=out,
                use_cache=True,
            )
            self.assertEqual((p2.get("meta") or {}).get("cache_status"), "hit")
            self.assertTrue((p2.get("meta") or {}).get("fingerprint"))

    def test_unavailable_source_is_tolerated(self):
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "lambda.py"), "w", encoding="utf-8") as f:
                f.write(
                    "import math\n"
                    "def handler(event, context=None):\n"
                    "    return math.sqrt(4)\n"
                )
            payload = extract_reachable_library_context(
                project_root=td,
                business_file=os.path.join(td, "lambda.py"),
                max_depth=3,
                exclude_modules=["builtins", "sys"],
                include_stdlib=True,
                library_paths=[],
            )
            libs = payload.get("libraries") or []
            # native stdlib modules may not have .py source; should not crash
            self.assertIsInstance(libs, list)


if __name__ == "__main__":
    unittest.main()

