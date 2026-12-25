"""Intent: Give the tests a Docker that runs nothing."""

from content_validator.dynamic.runner import OUTPUT_BYTES_MAX, CommandResult


# :::tst:::hlp:::
class FakeDocker:
    """Answer each Docker command from a small script; remember every call."""

    def __init__(self, **answers: CommandResult | BaseException) -> None:
        self.answers = answers
        self.calls: list[list[str]] = []

    def __call__(
        self, args: list[str], timeout_s: float, output_bytes_max: int = OUTPUT_BYTES_MAX
    ) -> CommandResult:
        self.calls.append(args)
        answer = self.answers.get(self.kind(args), CommandResult(code=0))
        if isinstance(answer, BaseException):
            raise answer
        return answer

    @staticmethod
    def kind(args: list[str]) -> str:
        """Name the command: the verb, or for `exec` the program it runs."""
        if args[0] != "exec":
            return args[0]
        for program in ("find", "sh", "cat", "rm"):
            if program in args:
                return program
        return "exec"

    def made(self, verb: str) -> list[str]:
        """Return the last word of each call of one kind."""
        return [args[-1] for args in self.calls if self.kind(args) == verb]
