"""Intent: Build the greeting text."""


def greet(name: str) -> str:
    """Return a greeting; an empty name gives a greeting to the world."""
    clean_name = name.strip()
    if not clean_name:
        return "Hello, world!"
    return f"Hello, {clean_name}!"
