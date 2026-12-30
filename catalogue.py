#!/usr/bin/env python3
"""Start, stop and list the sample projects in projects/.

    python catalogue.py                 list the projects and whether each is on
    python catalogue.py on meetplan     build it, start it and print the link
    python catalogue.py off meetplan    stop it; its saved data is kept

Each project runs in Docker under the same container and volume names that its
README uses, so the saved data is the same. "off" only stops the container; it
never deletes a volume.
"""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECTS_DIR = ROOT / "projects"

# Projects that have a web page. Only these can be switched on.
# "port" is the port on this computer; the page listens on 5173 inside the container.
# "command" runs inside the container; "data_dir" is where the project saves its data.
PAGES = {
    "meetplan": {
        "port": 5173,
        "command": "(cd api/src && python -m uvicorn meetplan.app:app --port 8000) & cd web && vite",
        "env": {"MEETPLAN_DB": "/home/runner/meetplan.db"},
        "data_dir": "/home/runner",
    },
}

CONTAINER_PORT = 5173

# Prefix for container, image and volume names. Empty in normal use; tests set it.
NAME_PREFIX = ""


def container_name(project):
    return f"{NAME_PREFIX}{project}"


def volume_name(project):
    return f"{container_name(project)}-data"


def find_projects():
    """Return the project folder names, skipping templates and hidden folders."""
    return sorted(
        path.name
        for path in PROJECTS_DIR.iterdir()
        if path.is_dir() and not path.name.startswith(("_", "."))
    )


def docker(*args, capture=False):
    """Run a docker command. Raises CalledProcessError if docker fails."""
    return subprocess.run(
        ["docker", *args],
        check=True,
        text=True,
        stdout=subprocess.PIPE if capture else None,
    )


def is_on(project):
    result = docker("ps", "-q", "--filter", f"name=^{container_name(project)}$", capture=True)
    return bool(result.stdout.strip())


def page_link(project):
    return f"http://localhost:{PAGES[project]['port']}"


def check_project(project):
    if project not in find_projects():
        raise SystemExit(f"No project called {project!r} in projects/.")


def turn_on(project):
    check_project(project)
    if project not in PAGES:
        raise SystemExit(f"{project} has no page to open, so it cannot be switched on.")
    if is_on(project):
        print(f"{project} is already on: {page_link(project)}")
        return

    name = container_name(project)
    page = PAGES[project]
    print(f"Building {name}, this can take a few minutes the first time ...")
    docker("build", "-t", name, str(PROJECTS_DIR / project))

    env_args = []
    for key, value in page["env"].items():
        env_args += ["-e", f"{key}={value}"]
    docker(
        "run", "-d", "--rm",
        "--name", name,
        "-p", f"127.0.0.1:{page['port']}:{CONTAINER_PORT}",
        *env_args,
        "-v", f"{volume_name(project)}:{page['data_dir']}",
        name,
        "sh", "-c", page["command"],
    )
    print(f"{project} is on: {page_link(project)}")


def turn_off(project):
    check_project(project)
    if project not in PAGES:
        raise SystemExit(f"{project} has no page, so it is never on.")
    if not is_on(project):
        print(f"{project} is already off.")
        return
    docker("stop", container_name(project))
    print(f"{project} is off. Its saved data is kept in the volume {volume_name(project)}.")


def show_list():
    print(f"{'project':<14}{'state':<10}page")
    for project in find_projects():
        if project not in PAGES:
            print(f"{project:<14}{'-':<10}no page to open")
            continue
        try:
            if is_on(project):
                state, note = "on", page_link(project)
            else:
                state, note = "off", f"python catalogue.py on {project}"
        except (OSError, subprocess.CalledProcessError):
            state, note = "unknown", "Docker is not running"
        print(f"{project:<14}{state:<10}{note}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Switch the sample projects on and off.")
    parser.add_argument("action", nargs="?", choices=["on", "off"], help="leave out to list the projects")
    parser.add_argument("project", nargs="?", help="the project folder name, such as meetplan")
    args = parser.parse_args(argv)

    try:
        if args.action is None:
            show_list()
        elif args.project is None:
            parser.error(f"name the project, for example: python catalogue.py {args.action} meetplan")
        elif args.action == "on":
            turn_on(args.project)
        else:
            turn_off(args.project)
    except subprocess.CalledProcessError as error:
        print(f"Docker failed with exit code {error.returncode}. Is Docker running?", file=sys.stderr)
        return 1
    except FileNotFoundError:
        print("Docker is not installed, or it is not on the PATH.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
