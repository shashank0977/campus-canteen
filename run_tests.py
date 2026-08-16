"""
run_tests.py

Offline test runner used ONLY because the build sandbox for this
project has no network access and could not `pip install pytest`.
See shim/pytest.py and README.md ("Why run_tests.py exists") for the
full explanation.

This script:
  1. Puts shim/ first on sys.path so `import pytest` resolves to the
     local shim instead of failing.
  2. Imports tests/conftest.py to collect fixtures.
  3. Imports every tests/test_*.py file.
  4. Runs every function starting with test_, resolving fixture
     arguments by name (one or two levels deep, which is all this
     project's fixtures need).
  5. Prints real PASS/FAIL output and a summary line, and exits
     non-zero if anything failed (same convention as pytest).

On a machine with network access, ignore this file and just run:
    pytest tests/ -v
"""

import importlib
import importlib.util
import os
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "shim"))
sys.path.insert(0, ROOT)

import pytest  # noqa: E402  (resolves to shim/pytest.py)


def discover_test_files():
    tests_dir = os.path.join(ROOT, "tests")
    files = sorted(
        f for f in os.listdir(tests_dir)
        if f.startswith("test_") and f.endswith(".py")
    )
    return files


def collect_fixtures(module):
    fixtures = {}
    for name in dir(module):
        obj = getattr(module, name)
        if isinstance(obj, pytest._Fixture):
            fixtures[obj.name] = obj
    return fixtures


def resolve_fixture(name, fixtures, cache, teardowns):
    """Resolve a fixture value by name, recursively resolving its own
    dependencies. Generator-based fixtures are advanced to their yield
    and their teardown (the code after yield) is queued to run later."""
    if name in cache:
        return cache[name]

    fixture_obj = fixtures[name]
    func = fixture_obj.func
    import inspect

    params = list(inspect.signature(func).parameters.keys())
    kwargs = {p: resolve_fixture(p, fixtures, cache, teardowns) for p in params}

    result = func(**kwargs)

    if inspect.isgenerator(result):
        value = next(result)
        teardowns.append(result)
    else:
        value = result

    cache[name] = value
    return value


def run():
    import inspect

    conftest_path = os.path.join(ROOT, "tests", "conftest.py")
    spec = importlib.util.spec_from_file_location("conftest", conftest_path)
    conftest = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(conftest)
    fixtures = collect_fixtures(conftest)

    test_files = discover_test_files()

    passed, failed, errors = 0, 0, []
    start = time.time()

    print(f"collected test files: {test_files}\n")

    for filename in test_files:
        modname = filename[:-3]
        path = os.path.join(ROOT, "tests", filename)
        spec = importlib.util.spec_from_file_location(modname, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        test_funcs = [
            (name, obj) for name, obj in vars(module).items()
            if name.startswith("test_") and inspect.isfunction(obj)
        ]

        for name, func in test_funcs:
            params = list(inspect.signature(func).parameters.keys())
            cache = {}
            teardowns = []
            test_id = f"{filename}::{name}"
            try:
                kwargs = {p: resolve_fixture(p, fixtures, cache, teardowns) for p in params}
                func(**kwargs)
                print(f"PASSED  {test_id}")
                passed += 1
            except Exception:
                print(f"FAILED  {test_id}")
                tb = traceback.format_exc()
                errors.append((test_id, tb))
                failed += 1
            finally:
                for gen in reversed(teardowns):
                    try:
                        next(gen)
                    except StopIteration:
                        pass

    elapsed = time.time() - start

    if errors:
        print("\n=================== FAILURES ===================")
        for test_id, tb in errors:
            print(f"\n----- {test_id} -----")
            print(tb)

    print(f"\n{passed} passed, {failed} failed in {elapsed:.2f}s")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(run())
