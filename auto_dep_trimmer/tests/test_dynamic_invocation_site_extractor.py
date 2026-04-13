import os
import tempfile
import unittest

from analysis.dynamic_invocation_site_extractor import extract_dynamic_invocation_sites


class TestDynamicInvocationSiteExtractor(unittest.TestCase):
    def _write_tmp_py(self, td: str, name: str, src: str) -> str:
        path = os.path.join(td, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(src)
        return path

    def test_handler_patterns_and_excerpt_truncation(self):
        with tempfile.TemporaryDirectory() as td:
            lam = self._write_tmp_py(
                td,
                "lambda.py",
                "\n".join(
                    [
                        "import importlib",
                        "handlers = None",
                        "def handler(event, context=None):",
                        "    k = event.get('k')",
                        "    x = handlers.get(k)(event)",
                        "    attr = event.get('method')",
                        "    obj = context.obj if context else None",
                        "    y = getattr(obj, attr)(event)",
                        "    name = event.get('mod')",
                        "    mod = importlib.import_module(name)",
                        "    z = mod.run(event)",
                        "    expr = event.get('expr')",
                        "    w = eval(expr)(event)",
                        "    return x, y, z, w",
                    ]
                )
                + "\n",
            )

            max_excerpt_chars = 60
            res = extract_dynamic_invocation_sites(
                lam,
                [],
                max_handler_sites=50,
                max_library_sites=50,
                max_excerpt_chars=max_excerpt_chars,
            )
            sites = res.get("handler_sites") or []
            self.assertTrue(len(sites) > 0, "expected some dynamic sites from handler")

            # Basic schema checks.
            for s in sites:
                self.assertIn("site_type", s)
                self.assertIn("site_snippet", s)
                self.assertIn("excerpt", s)
                self.assertIn("line", s)
                self.assertIn("file", s)
                self.assertIn("resolution_hints", s)
                self.assertIn("candidate_targets", s)
                self.assertIn("related_event_keys", s)
                self.assertIn("uncertainty_level", s)
                self.assertLessEqual(len(s.get("excerpt") or ""), max_excerpt_chars)

            types = {s.get("site_type") for s in sites}
            self.assertIn("dispatcher_registry", types)
            self.assertIn("getattr_attr_access", types)
            self.assertIn("dynamic_import", types)
            self.assertIn("eval_exec", types)

            # Related event keys should be derivable for at least one dispatch site.
            disp = [s for s in sites if s.get("site_type") == "dispatcher_registry"]
            self.assertTrue(disp, "expected dispatcher sites")
            any_related = any("k" in (s.get("related_event_keys") or []) for s in disp)
            self.assertTrue(any_related, "expected related_event_keys to include 'k' for dispatcher")

    def test_library_sites_static_reachable_function(self):
        with tempfile.TemporaryDirectory() as td:
            # library root: mylib/
            pkg = os.path.join(td, "mylib")
            os.makedirs(pkg, exist_ok=True)

            impl = os.path.join(pkg, "impl.py")
            with open(impl, "w", encoding="utf-8") as f:
                f.write(
                    "\n".join(
                        [
                            "def process(event):",
                            "    k = event.get('k')",
                            "    return handlers.get(k)(event)",
                            "",
                        ]
                    )
                    + "\n"
                )

            with open(os.path.join(pkg, "__init__.py"), "w", encoding="utf-8") as f:
                f.write("from .impl import process\n")

            lam = self._write_tmp_py(
                td,
                "lambda.py",
                "\n".join(
                    [
                        "from mylib import process",
                        "handlers = None",
                        "def handler(event, context=None):",
                        "    return process(event)",
                        "",
                    ]
                )
                + "\n",
            )

            res = extract_dynamic_invocation_sites(
                lam,
                [pkg],
                max_handler_sites=20,
                max_library_sites=20,
                max_excerpt_chars=200,
            )
            lib_sites = res.get("library_sites") or []
            self.assertTrue(len(lib_sites) > 0, "expected some library dynamic sites")
            for s in lib_sites:
                self.assertEqual(s.get("file"), impl)
                self.assertLessEqual(len(s.get("excerpt") or ""), 200)

            types = {s.get("site_type") for s in lib_sites}
            self.assertIn("dispatcher_registry", types)


if __name__ == "__main__":
    unittest.main()

