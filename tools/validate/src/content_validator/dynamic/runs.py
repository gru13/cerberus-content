"""Intent: Judge the test runs of one image."""

import time
from collections import Counter

from pydantic import BaseModel, ConfigDict

from content_validator.contract.patterns import matches
from content_validator.contract.schemas import ProjectConfig
from content_validator.dynamic.junit import Outcome, list_reports, read_reports
from content_validator.dynamic.runner import DOCKER_SECONDS_MAX, Docker, new_container
from content_validator.report import CheckResult, result, skipped

TEST_SECONDS_MAX = 120
TEST_SECONDS_WARN = 30
RUN_COUNT = 3

# ==================== DATA ====================


# :::sch:::out:::
class TestRun(BaseModel):
    """The result of one test run; `problem` is empty when the run passes."""

    __test__ = False  # Stops pytest from reading this class as a test.
    model_config = ConfigDict(extra="forbid", frozen=True)

    problem: str = ""
    tests: list[tuple[str, Outcome]] = []
    seconds: float = 0
    output: str = ""


# ==================== HELPERS ====================


def _problem(code: int, tests: list[tuple[str, Outcome]] | None) -> str:
    """Return why a finished run does not pass, or an empty text.

    Functional: Pass needs exit 0, a readable report, one test or more, and all passed.
    Technical: Checks the exit status first, then the report.
    """
    not_passed = sum(1 for _, outcome in tests or [] if outcome != "passed")
    if code != 0:
        return f"The command stops with status {code}. {not_passed} tests do not pass."
    if tests is None:
        return "The validator cannot read the test report."
    if not tests:
        return "The run writes no test in a JUnit report."
    if not_passed:
        return f"{not_passed} tests do not pass."
    return ""


def _common(counts: list[Counter[tuple[str, Outcome]]]) -> Counter[tuple[str, Outcome]]:
    """Return the test results that every run has.

    Functional: A test that changes between runs is not in the result.
    Technical: `&` keeps the lowest count of each test.
    """
    common = counts[0]
    for count in counts[1:]:
        common = common & count
    return common


# ==================== CORE ====================


# :::srv:::flow:::
def run_tests(
    docker: Docker, image: str, config: ProjectConfig, script: str, removed: list[str]
) -> TestRun:
    """Run `run-tests` one time in a new container.

    Functional: `removed` files are deleted as root before the run.
    Technical: A report that is in the image before the run is a problem, because it would
        look like a result. A timeout ends when the container is removed.
    Limits: 120 s for the tests.
    Errors: DockerFailedError.
    """
    with new_container(docker, image) as name:
        if removed:
            args = ["exec", "--user", "0", "-w", config.workdir, name, "rm", "-f", "--", *removed]
            if docker(args, DOCKER_SECONDS_MAX).code != 0:
                return TestRun(problem="The validator cannot remove the grading tests.")
        if list_reports(docker, name, config.workdir, config.test_report):
            return TestRun(problem="The image holds a test report before the run.")
        start = time.monotonic()
        args = ["exec", "-w", config.workdir, name, "sh", "-c", script]
        done = docker(args, TEST_SECONDS_MAX)
        seconds = time.monotonic() - start
        if done.timed_out:
            problem = f"The tests run longer than {TEST_SECONDS_MAX} s."
            return TestRun(problem=problem, seconds=seconds, output=done.tail)
        paths = list_reports(docker, name, config.workdir, config.test_report)
        tests = None if paths is None else read_reports(docker, name, config.workdir, paths)
        problem = _problem(done.code, tests)
        output = done.tail if problem else ""
        return TestRun(problem=problem, tests=tests or [], seconds=seconds, output=output)


# :::bl:::
def judge_runs(runs: list[TestRun]) -> list[CheckResult]:
    """Turn the three full runs into the pass, stable, and time results.

    Functional: Stable means the same set of test ids and results in each run.
    Technical: `Counter` also counts two tests with the same id.
    """
    failed = [f"run {n}: {run.problem}" for n, run in enumerate(runs, 1) if run.problem]
    passed = result(
        "tests.pass",
        failed,
        "All tests pass in each of the 3 runs.",
        "A test run does not pass.",
        "fail",
    )
    output = next((run.output for run in runs if run.output), "")
    counts = [Counter(run.tests) for run in runs]
    changed = sorted({f"{t}: {o}" for count in counts for t, o in (count - _common(counts))})
    stable = result(
        "tests.stable",
        changed,
        "The 3 runs give the same tests and results.",
        "The runs give different tests or results.",
        "fail",
    )
    if not any(counts):
        stable = skipped("tests.stable", "There are no test results to compare.")
    slowest = max(run.seconds for run in runs)
    timing = CheckResult(
        check="tests.time",
        status="warn" if slowest > TEST_SECONDS_WARN else "pass",
        message=f"The slowest run takes {slowest:.1f} s. The goal is {TEST_SECONDS_WARN} s.",
    )
    return [passed.model_copy(update={"output": output}), stable, timing]


# :::srv:::flow:::
def check_tests(
    docker: Docker, image: str, config: ProjectConfig, script: str, files: list[str]
) -> list[CheckResult]:
    """Run the tests 3 times, then 1 time without the grading tests.

    Functional: The run without grading tests must pass and must have fewer of the same tests.
    Technical: The runs go one after another, so one run does not slow a different one.
    Errors: DockerFailedError.
    """
    runs = [run_tests(docker, image, config, script, []) for _ in range(RUN_COUNT)]
    results = judge_runs(runs)
    if not config.grading_tests:
        return [*results, skipped("tests.grading", "The project has no grading_tests.")]
    removed = [path for path in files if matches(config.grading_tests, path)]
    partial = run_tests(docker, image, config, script, removed)
    problems = [partial.problem] if partial.problem else []
    if not partial.problem and not Counter(partial.tests) < Counter(runs[0].tests):
        problems = ["The grading tests add no test, or change the other tests."]
    grading = result(
        "tests.grading",
        problems,
        "The project passes without the grading tests, and they add tests.",
        "The run without the grading tests is not correct.",
        "fail",
    )
    return [*results, grading.model_copy(update={"output": partial.output})]
