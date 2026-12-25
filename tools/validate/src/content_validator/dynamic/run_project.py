"""Intent: Check what `run-project` does in a container."""

import time

from content_validator.contract.schemas import ProjectConfig
from content_validator.dynamic.runner import DOCKER_SECONDS_MAX, Docker, new_container
from content_validator.report import CheckResult

RUN_SECONDS_MAX = 30
POLL_SECONDS = 0.5
RUN_LOG = "/tmp/cerberus-run.log"  # noqa: S108
LISTEN_STATE = "0A"
# `0.0.0.0` and `::` as /proc writes them.
ALL_ADDRESSES = frozenset({"0" * 8, "0" * 32})

# ==================== HELPERS ====================


def _listeners(table: str) -> list[tuple[bool, int]]:
    """Return `(open to all addresses, port)` for each listening socket.

    Functional: Reads the text of /proc/net/tcp and /proc/net/tcp6.
    Technical: Column 2 is `ADDRESS:PORT` in hex; column 4 is the state.
    """
    found: list[tuple[bool, int]] = []
    for line in table.split("\n"):
        columns = line.split()
        if len(columns) > 3 and columns[3] == LISTEN_STATE:
            address, port = columns[1].split(":")
            found.append((address in ALL_ADDRESSES, int(port, 16)))
    return found


def _problem(found: list[tuple[bool, int]], port: int) -> str:
    """Say what is wrong with the listening sockets, or return an empty text.

    Functional: Only the `preview_port` counts.
    Technical: An open socket passes; a loopback socket names the bind rule.
    """
    wanted = [is_open for is_open, number in found if number == port]
    if any(wanted):
        return ""
    if wanted:
        return "The server listens on the loopback address only. Listen on 0.0.0.0."
    return f"No server listens on the preview_port {port}."


def _result(problem: str, good: str, output: str) -> CheckResult:
    """Make the `run.project` result; the output shows only for a failure."""
    if problem:
        return CheckResult(check="run.project", status="fail", message=problem, output=output)
    return CheckResult(check="run.project", status="pass", message=good)


# ==================== CORE ====================


# :::srv:::flow:::
def check_server(
    docker: Docker, image: str, config: ProjectConfig, script: str, port: int
) -> CheckResult:
    """Start `run-project` and wait until it opens the preview port.

    Functional: Fails when the port is not open to all addresses in time.
    Technical: Starts the script detached with a log file, then reads /proc/net in a loop.
    Limits: 30 s.
    Errors: DockerFailedError.
    """
    with new_container(docker, image) as name:
        command = f"{script.rstrip()} > {RUN_LOG} 2>&1"
        args = ["exec", "--detach", "-w", config.workdir, name, "sh", "-c", command]
        started = docker(args, DOCKER_SECONDS_MAX)
        deadline = time.monotonic() + RUN_SECONDS_MAX
        problem = "The command run-project does not start."
        while started.code == 0:
            tables = ["exec", name, "cat", "/proc/net/tcp", "/proc/net/tcp6"]
            found = _listeners(docker(tables, DOCKER_SECONDS_MAX).output.decode(errors="replace"))
            problem = _problem(found, port)
            if not problem or time.monotonic() > deadline:
                break
            time.sleep(POLL_SECONDS)
        output = started.tail
        if problem and started.code == 0:
            output = docker(["exec", name, "cat", RUN_LOG], DOCKER_SECONDS_MAX).tail
        return _result(problem, "The server opens the preview_port to all addresses.", output)


# :::srv:::flow:::
def check_command(docker: Docker, image: str, config: ProjectConfig, script: str) -> CheckResult:
    """Run `run-project` of an app that opens no port.

    Functional: The command must stop with status 0 in time.
    Technical: A command that still runs is stopped when the container is removed.
    Limits: 30 s.
    Errors: DockerFailedError.
    """
    with new_container(docker, image) as name:
        args = ["exec", "-w", config.workdir, name, "sh", "-c", script]
        done = docker(args, RUN_SECONDS_MAX)
        problem = ""
        if done.timed_out:
            problem = f"Still running after {RUN_SECONDS_MAX} s. A server needs preview_port."
        elif done.code != 0:
            problem = f"The command run-project stops with status {done.code}."
        return _result(problem, "The command run-project ends with status 0.", done.tail)
