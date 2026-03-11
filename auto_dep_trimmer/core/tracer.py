
import sys
import os
import coverage
import importlib.util

class Tracer:
    def __init__(self, target_script_path, library_paths):
        self.target_script = os.path.abspath(target_script_path)
        self.library_paths = [os.path.abspath(p) for p in library_paths]
        self.cov = coverage.Coverage(source=self.library_paths)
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
                if filepath.endswith('.py') and any(filepath.startswith(lp) for lp in self.library_paths):
                    if filepath not in self.covered_lines:
                        # Mark as covered (but with empty lines set if coverage missed it)
                        self.covered_lines[filepath] = set()
                        
        return self.covered_lines

    def _analyze_coverage(self):

        self.cov.load()
        for filename in self.cov.get_data().measured_files():
            if any(filename.startswith(lp) for lp in self.library_paths):
                lines = self.cov.get_data().lines(filename)
                if lines:
                    self.covered_lines[filename] = set(lines)
