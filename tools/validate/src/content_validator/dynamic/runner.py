"""Intent: Run the Docker program with limits."""

import os
import shutil
import signal
import subprocess
import threading
from collections.abc import Generator
from contextlib import contextmanager
from secrets import token_hex
from typing import Protocol

from pydantic import BaseModel, ConfigDict

from content_validator.dynamic.errors import DockerFailedError, DockerUnavailableError

OUTPUT_BYTES_MAX = 1024 * 1024
TAIL_LINES = 20
DOCKER_SECONDS_MAX = 60
# The container stops by itself after this time, if the validator cannot remove it.
CONTAINER_SECONDS_MAX = 600

# ==================== DATA ====================


# :::sch:::out:::
class CommandResult(BaseModel):
    """What one Docker command gives back."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    code: int
    output: bytes = b""
    truncated: bool = False
    timed_out: bool = False

    @property
    def tail(self) -> str:
        """Return the last lines of the output as text."""
        lines = self.output.decode("utf-8", errors="replace").rstrip().split("\n")
        return "\n".join(lines[-TAIL_LINES:])


# ==================== INTERFACES ====================


# :::itf:::
class Docker(Protocol):
    """Run one Docker command; tests use a fake."""

    def __call__(
        self, args: list[str], timeout_s: float, output_bytes_max: int = OUTPUT_BYTES_MAX
    ) -> CommandResult:
        """Run `docker <args>` with a time limit and an output limit."""
        ...


# ==================== HELPERS ====================


def _stop(process: subprocess.Popen[bytes]) -> bool:
    """Kill the process group of a client; return False if the system refuses.

    Functional: The caller knows when a client stays alive.
    Technical: AppArmor can refuse a signal to the Docker client of a snap.
    """
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except PermissionError:
        return False
    process.wait()
    return True


# ==================== CORE ====================


# :::prv:::
# never outlives its limit
def run_docker(
    args: list[str], timeout_s: float, output_bytes_max: int = OUTPUT_BYTES_MAX
) -> CommandResult:
    """Run `docker <args>` and keep the last part of its output.

    Functional: Stops the client at the time limit, and also on Ctrl-C. If the system
        refuses the stop, the removal of the container ends an `exec` client. A build has no
        container, so that case is an error.
    Technical: List arguments, no shell. A thread reads the pipe, so the output cannot fill
        the memory. The client gets its own process group, so its child programs stop too.
    Limits: `timeout_s` seconds; `output_bytes_max` bytes of stdout and stderr together.
    Errors: DockerUnavailableError (no Docker program), DockerFailedError (a build that the
        validator cannot stop).
    """
    program = shutil.which("docker")
    if program is None:
        raise DockerUnavailableError(details={"reason": "The docker program is not on PATH."})
    process = subprocess.Popen(  # noqa: S603
        [program, *args],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    buffer = bytearray()

    def read_pipe() -> None:
        """Keep the end of the client output.

        Functional: Keeps one byte more than the limit, to show that output was lost.
        Technical: Reads blocks until the pipe closes, and cuts the front of the buffer.
        """
        assert process.stdout is not None  # noqa: S101
        while chunk := process.stdout.read(65536):
            buffer.extend(chunk)
            del buffer[: -(output_bytes_max + 1)]

    reader = threading.Thread(target=read_pipe, daemon=True)
    reader.start()
    timed_out = False
    try:
        process.wait(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        timed_out = True
    finally:
        stopped = process.poll() is not None or _stop(process)
        if stopped:
            reader.join(timeout=10)
        elif args[0] == "build":
            reason = "The system refuses to stop the build. Remove the image when it ends."
            raise DockerFailedError(details={"reason": reason, "image": args[-2]})
    return CommandResult(
        code=process.returncode if stopped else -signal.SIGKILL,
        output=bytes(buffer[-output_bytes_max:]),
        truncated=len(buffer) > output_bytes_max,
        timed_out=timed_out,
    )


# :::srv:::write:::
def remove(docker: Docker, args: list[str]) -> None:
    """Run a remove command; a failure must reach the user.

    Functional: A name that does not exist is not a failure, because `--force` is used.
    Technical: The last argument is the name that stays behind if this fails.
    Errors: DockerFailedError.
    """
    done = docker(args, DOCKER_SECONDS_MAX)
    if done.code != 0:
        details = {"left_behind": args[-1], "reason": done.tail[-300:]}
        raise DockerFailedError(details=details)


# :::srv:::write:::
@contextmanager
def new_container(docker: Docker, image: str) -> Generator[str]:
    """Start a new isolated container and always remove it.

    Functional: Gives the container name. No network. Removes it also after Ctrl-C.
    Technical: The name is chosen first, so the `finally` part can remove a half start.
        `sleep` keeps the container alive; `rm --force` kills every process in it.
    Limits: 4 GiB memory, 2 CPUs, 512 processes, 600 s life.
    Errors: DockerFailedError (the container does not start or cannot be removed).
    """
    name = f"{image}-{token_hex(3)}"
    limits = ["--network", "none", "--memory", "4g", "--cpus", "2", "--pids-limit", "512"]
    args = ["run", "--detach", "--name", name, *limits, "--entrypoint", "sleep", image]
    try:
        started = docker([*args, str(CONTAINER_SECONDS_MAX)], DOCKER_SECONDS_MAX)
        if started.code != 0 or started.timed_out:
            raise DockerFailedError(details={"reason": started.tail[-300:]})
        yield name
    finally:
        remove(docker, ["rm", "--force", "--volumes", name])
