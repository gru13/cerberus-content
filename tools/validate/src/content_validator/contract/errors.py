"""Intent: Define the errors of the contract module."""

from typing import ClassVar

from content_validator.errors import ValidatorError


class FileReadError(ValidatorError):
    """A file is missing, is too large, or is not UTF-8 text."""

    code: ClassVar[str] = "contract.file.unreadable"
    message: ClassVar[str] = "The validator cannot read the file."


class ConfigInvalidError(ValidatorError):
    """project.yaml breaks a rule; the details name each field."""

    code: ClassVar[str] = "contract.config.invalid"
    message: ClassVar[str] = "The file project.yaml is not valid."


class ReadonlyInvalidError(ValidatorError):
    """readonly.json breaks a rule."""

    code: ClassVar[str] = "contract.readonly.invalid"
    message: ClassVar[str] = "The file readonly.json is not valid."
