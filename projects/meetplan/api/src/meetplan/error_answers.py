"""Intent: Turn every error into the same kind of HTTP answer."""

from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException

from meetplan.errors import InputInvalidError, MeetplanError

# The code and message for the errors that the web framework finds itself.
HTTP_ERRORS = {
    404: ("http.not_found", "This address does not exist."),
    405: ("http.method_not_allowed", "This address does not allow this method."),
}
HTTP_ERROR_OTHER = ("http.error", "The request could not be handled.")

# ==================== DATA ====================


# :::sch:::out:::
class ErrorBody(BaseModel):
    """The body of every error answer."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    code: str
    message: str
    details: dict[str, str]


# ==================== HELPERS ====================


def _answer(status: int, body: ErrorBody, headers: Mapping[str, str] | None = None) -> JSONResponse:
    """Build the HTTP answer for one error."""
    return JSONResponse(body.model_dump(), status_code=status, headers=headers)


def _answer_own_error(request: Request, error: MeetplanError) -> JSONResponse:
    """Answer with the fixed code, message, and status of our own error."""
    body = ErrorBody(code=error.code, message=error.message, details=error.details)
    return _answer(error.http_status, body)


def _field_of(location: tuple[int | str, ...]) -> str:
    """Give the plain field name of a problem: the last text part of its place."""
    return [part for part in location if isinstance(part, str)][-1]


# never the sent value
def _answer_invalid_input(request: Request, error: RequestValidationError) -> JSONResponse:
    """Answer a request that does not fit its schema.

    Functional: `details` names each wrong field and the reason, such as "title".
    Technical: Takes only `loc` and `msg` of each problem, because `input` holds the sent value.
    """
    details = {_field_of(problem["loc"]): str(problem["msg"]) for problem in error.errors()}
    return _answer_own_error(request, InputInvalidError(details=details))


def _answer_http_error(request: Request, error: HTTPException) -> JSONResponse:
    """Answer an unknown address, a wrong method, or another framework error.

    Functional: Keeps the status and the headers, such as `Allow`.
    Technical: Looks up our code and message by the status.
    """
    code, message = HTTP_ERRORS.get(error.status_code, HTTP_ERROR_OTHER)
    body = ErrorBody(code=code, message=message, details={})
    return _answer(error.status_code, body, error.headers)


def _answer_unexpected(request: Request, error: Exception) -> JSONResponse:
    """Answer a fault that no code expects, without showing what is inside.

    Functional: Status 500 in the usual shape. The server log still gets the fault.
    Technical: Starlette calls this last, and then raises the fault again for the log.
    """
    return _answer_own_error(request, MeetplanError())


# ==================== CORE ====================


# :::inf:::
def add_error_handlers(app: FastAPI) -> None:
    """Connect each kind of error to its answer.

    Functional: Every error answer has `code`, `message`, and `details`.
    Technical: Registers one handler for each kind of exception on the app.
    """
    app.exception_handler(MeetplanError)(_answer_own_error)
    app.exception_handler(RequestValidationError)(_answer_invalid_input)
    app.exception_handler(HTTPException)(_answer_http_error)
    app.exception_handler(Exception)(_answer_unexpected)
