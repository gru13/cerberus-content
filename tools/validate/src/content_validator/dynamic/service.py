"""Intent: Run every dynamic check on one image of a project."""

from pathlib import Path
from secrets import token_hex

from content_validator.contract.schemas import ProjectConfig
from content_validator.dynamic.errors import DockerUnavailableError
from content_validator.dynamic.run_project import check_command, check_server
from content_validator.dynamic.runner import DOCKER_SECONDS_MAX, Docker, remove
from content_validator.dynamic.runs import check_tests
from content_validator.report import CheckResult, skipped
from content_validator.tasks.schemas import TaskFile
from content_validator.tasks.service import script_for

BUILD_SECONDS_MAX = 15 * 60
IMAGE_PREFIX = "cerberus-validate-"
DYNAMIC_CHECKS = (
    "build.image",
    "tests.pass",
    "tests.stable",
    "tests.time",
    "tests.grading",
    "run.project",
)

# ==================== CORE ====================


# :::srv:::flow:::
def run_dynamic(
    root: Path, config: ProjectConfig, tasks: TaskFile, files: list[str], docker: Docker
) -> list[CheckResult]:
    """Build the image, run the checks, and remove the image.

    Functional: A missing daemon is an error, never a pass. A failed build skips the rest.
    Technical: A random tag, so two validations do not share an image.
    Limits: 15 minutes for the build.
    Errors: DockerUnavailableError, DockerFailedError.
    """
    ping = docker(["version", "--format", "{{.Server.Version}}"], DOCKER_SECONDS_MAX)
    if ping.code != 0 or ping.timed_out:
        raise DockerUnavailableError(details={"reason": ping.tail[-300:]})
    image = f"{IMAGE_PREFIX}{config.name}-{token_hex(4)}"
    try:
        build = ["build", "--progress=plain", "--tag", image, str(root)]
        built = docker(build, BUILD_SECONDS_MAX)
        if built.code != 0 or built.timed_out:
            late = "The build runs longer than 15 minutes."
            message = late if built.timed_out else "The image does not build."
            failed = CheckResult(
                check="build.image", status="fail", message=message, output=built.tail
            )
            rest = [skipped(check, "The build fails.") for check in DYNAMIC_CHECKS[1:]]
            return [failed, *rest]
        results = [CheckResult(check="build.image", status="pass", message="The image builds.")]
        test_script = script_for(tasks, "run-tests", config.workdir)
        results += check_tests(docker, image, config, test_script, files)
        run_script = script_for(tasks, "run-project", config.workdir)
        if config.preview_port is None:
            results.append(check_command(docker, image, config, run_script))
        else:
            port = config.preview_port
            results.append(check_server(docker, image, config, run_script, port))
        return results
    finally:
        remove(docker, ["rmi", "--force", image])
