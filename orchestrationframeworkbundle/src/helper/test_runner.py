"""Lightweight unit-testing helpers for the OrchestrationFramework project.

Register test functions with the ``test`` decorator, then call
``run_tests`` to execute them. The runner reports which methods
succeeded and which failed, with the failure reason per method, and can
optionally email the failure report through ``notifications``.

Example::

    from helper.test_runner import test, assert_equal, run_tests

    @test
    def addition_works():
        assert_equal(1 + 1, 2)

    @test
    def cast_handles_bad_input():
        assert_equal(cast("abc"), None)

    report = run_tests()
"""

import time
import traceback

# Registry of test functions, in registration order.
_registered_tests = []


def test(func):
    """Decorator that registers a function as a unit test.

    The function is returned unmodified so it can still be called
    directly. Re-registering a test with the same name replaces the
    earlier version, so re-running a cell or module does not duplicate
    tests.
    """
    _registered_tests.append(func)
    return func


def clear_tests():
    """Remove all registered tests (e.g. between test groups)."""
    _registered_tests.clear()


def assert_equal(actual, expected, msg=None):
    """Raise AssertionError when actual != expected, showing both values."""
    if actual != expected:
        detail = f"expected {expected!r} but got {actual!r}"
        raise AssertionError(f"{msg}: {detail}" if msg else detail)


def assert_true(condition, msg=None):
    """Raise AssertionError when ``condition`` is falsy."""
    if not condition:
        raise AssertionError(msg or "condition was unexpectedly false")


class TestReport:
    """Outcome of a ``run_tests`` call.

    Attributes:
        results: list of dicts with "name", "passed", "error",
            "traceback" and "duration_s" per test, in run order.
    Properties ``passed`` and ``failed`` filter ``results``;
    ``all_passed`` is True when nothing failed.
    """

    def __init__(self, results):
        self.results = results

    @property
    def passed(self):
        return [r for r in self.results if r["passed"]]

    @property
    def failed(self):
        return [r for r in self.results if not r["passed"]]

    @property
    def all_passed(self):
        return not self.failed


def run_tests(tests=None, stop_on_failure=False,
              notify_failures_to=None, **smtp_kwargs) -> TestReport:
    """Run unit tests and report which methods succeeded and which failed.

    Args:
        tests: iterable of test functions. Defaults to every function
            registered with the ``test`` decorator (later registrations
            of the same name replace earlier ones).
        stop_on_failure: stop at the first failure instead of running
            the remaining tests.
        notify_failures_to: optional email address or list of addresses
            that receive the failure report (formatted report plus the
            tracebacks) when any test fails. SMTP keyword arguments
            (smtp_host, username, password, sender, ...) are forwarded
            to ``notifications.send_email_notification``.

    Prints the per-method PASS/FAIL report and returns the TestReport so
    callers can branch on ``report.all_passed`` programmatically.
    """
    if tests is not None:
        selected = list(tests)
    else:
        # Keep the latest registration per test name, preserving order.
        selected = list({f.__name__: f for f in _registered_tests}.values())

    results = []
    for func in selected:
        name = func.__name__
        start = time.perf_counter()
        try:
            func()
            results.append({"name": name, "passed": True, "error": None,
                            "traceback": None,
                            "duration_s": time.perf_counter() - start})
        except Exception as exc:
            results.append({"name": name, "passed": False,
                            "error": f"{type(exc).__name__}: {exc}",
                            "traceback": traceback.format_exc(),
                            "duration_s": time.perf_counter() - start})
            if stop_on_failure:
                break

    report = TestReport(results)
    print(format_test_report(report))

    if notify_failures_to and report.failed:
        from . import notifications
        body = (
            format_test_report(report)
            + "\n\nFailed test tracebacks:\n\n"
            + "\n\n".join(f"--- {r['name']} ---\n{r['traceback']}"
                           for r in report.failed)
        )
        notifications.send_email_notification(
            subject=(f"OrchestrationFramework: {len(report.failed)} of "
                     f"{len(report.results)} unit tests failed"),
            body=body,
            recipients=notify_failures_to,
            **smtp_kwargs,
        )

    return report


def format_test_report(report: TestReport) -> str:
    """Render a TestReport as an aligned per-method PASS/FAIL table."""
    if not report.results:
        return "(no tests ran)"

    headers = ("test", "status", "secs", "error")
    rows = [
        [r["name"], "PASS" if r["passed"] else "FAIL",
         f"{r['duration_s']:.3f}", r["error"] or ""]
        for r in report.results
    ]
    widths = [max(len(h), *(len(row[i]) for row in rows))
              for i, h in enumerate(headers)]

    def line(values):
        return "  ".join(value.ljust(widths[i])
                         for i, value in enumerate(values))

    lines = [line(headers), "  ".join("-" * w for w in widths)]
    lines.extend(line(row) for row in rows)
    lines.append("")
    lines.append(f"Total: {len(report.results)}  |  "
                 f"Passed: {len(report.passed)}  |  "
                 f"Failed: {len(report.failed)}")
    return "\n".join(lines)
