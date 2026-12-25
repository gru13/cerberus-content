"""Intent: Define the errors of the dynamic module."""

from typing import ClassVar

from content_validator.errors import ValidatorError


class DockerUnavailableError(ValidatorError):
    """The Docker program is missing, or the daemon does not answer."""

    code: ClassVar[str] = "dynamic.docker.unavailable"
    message: ClassVar[str] = "Docker is not available. Start Docker, or use --static-only."


class DockerFailedError(ValidatorError):
    """A Docker operation of the validator itself fails."""

    code: ClassVar[str] = "dynamic.docker.failed"
    message: ClassVar[str] = "A Docker operation fails."
