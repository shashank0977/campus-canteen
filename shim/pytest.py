"""
shim/pytest.py

IMPORTANT - READ evidence/AI_CHANGE_LOOP.md AND README.md FIRST.

This is NOT the real pytest. The build sandbox used to develop this
project has no network access, so `pip install pytest` was not
possible here. Rather than fake test output, this file implements the
small subset of pytest's API that the test suite actually uses
(`@pytest.fixture`, `pytest.raises`), so the real test files in
tests/test_*.py could still be genuinely executed and their real
output captured.

The test files themselves are written in standard, unmodified pytest
syntax. On a machine with internet access, running:

    pip install -r requirements.txt
    pytest tests/ -v

runs the exact same test files with the real pytest, no changes
needed. This shim is only a local stand-in for the sandbox that built
this project.
"""


class _Fixture:
    def __init__(self, func):
        self.func = func
        self.name = func.__name__


def fixture(func):
    return _Fixture(func)


class raises:
    """Minimal stand-in for pytest.raises used as a context manager."""

    def __init__(self, expected_exception):
        self.expected_exception = expected_exception
        self.exception = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            raise AssertionError(f"Expected {self.expected_exception} to be raised, but nothing was raised.")
        if not issubclass(exc_type, self.expected_exception):
            return False
        self.exception = exc_val
        return True


class _Mark:
    @staticmethod
    def parametrize(argnames, argvalues):
        def decorator(func):
            func._parametrize = (argnames, argvalues)
            return func
        return decorator


mark = _Mark()
