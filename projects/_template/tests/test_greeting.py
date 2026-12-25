"""Intent: Test the greeting text."""

from greeter.greeting import greet


def test_greets_a_person() -> None:
    assert greet("Ada") == "Hello, Ada!"


def test_removes_spaces_around_the_name() -> None:
    assert greet("  Ada ") == "Hello, Ada!"


def test_empty_name_greets_the_world() -> None:
    assert greet("   ") == "Hello, world!"
