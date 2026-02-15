
import sys
import os
import coverage
import importlib.util

class Tracer:
    def __init__(self, target_script_path, library_path):
        self.target_script = os.path.abspath(target_script_path)
        self.library_path = os.path.abspath(library_path)
        self.cov = coverage.Coverage(source=[self.library_path])
        self.covered_lines = {}  # File -> Set of Lines

    def run_trace(self):
        print(f"Tracing {self.target_script}...")
        self.cov.start()
        
        script_dir = os.path.dirname(self.target_script)
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)
            
        try:
            # Load and execute the module
            spec = importlib.util.spec_from_file_location("__main__", self.target_script)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                sys.modules["__main__"] = module
                spec.loader.exec_module(module)
        except Exception as e:
            print(f"Error during tracing execution: {e}")
        finally:
            self.cov.stop()
            self.cov.save()

        self._analyze_coverage()
        
        # Augment with sys.modules to catch files loaded but not traced by coverage
        # (e.g. imported via C-extensions or before coverage start if any)
        for name, module in sys.modules.items():
            if hasattr(module, '__file__') and module.__file__:
                filepath = os.path.abspath(module.__file__)
                if filepath.startswith(self.library_path):
                    if filepath not in self.covered_lines:
                        # Mark as covered (but with empty lines set if coverage missed it)
                        # Rewriter will treat empty set as "prune everything to pass"
                        # which is better than "delete file" or "leave untouched".
                        # But if it's imported, we usually want to keep definitions?
                        # If coverage missed lines, we assume we can safe-prune body?
                        # Or should we assume "keep structure"?
                        # Let's start with empty set (aggressive pruning).
                        self.covered_lines[filepath] = set()
                        
        return self.covered_lines

    def _analyze_coverage(self):

        self.cov.load()
        for filename in self.cov.get_data().measured_files():
            if filename.startswith(self.library_path):
                lines = self.cov.get_data().lines(filename)
                if lines:
                    self.covered_lines[filename] = set(lines)
