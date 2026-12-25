# Project contract

The rules that every folder in `projects/` follows. The validator checks them. To add a project step by step, read [CONTRIBUTING.md](../CONTRIBUTING.md).

## Files

| File | Why it is there |
|---|---|
| `Dockerfile` | Builds the full environment of the project |
| `.vscode/tasks.json` | Has the two commands that Cerberus runs |
| `project.yaml` | Tells Cerberus about the project |
| `README.md` | Tells the learner what the app is |

The source code and the tests can have any structure.

## project.yaml

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | The folder name: lowercase letters, digits, and hyphens. It is permanent, because image names use it |
| `title`, `description` | yes | Text for the project list |
| `languages` | yes | For example `[python]` |
| `editable` | yes | Patterns of the files that the learner can change |
| `readonly_extra` | no | Patterns of more files that stay read-only |
| `test_report` | yes | Pattern of the JUnit XML files that `run-tests` writes |
| `workdir` | yes | The project folder in the container, for example `/workspace`. Letters, digits, `.`, `_`, and `-` only |
| `difficulty` | yes | 1 (easy) to 5 (hard) |
| `tags` | no | Words for search |
| `preview_port` | no | The main port of the app, from 1024 to 65535. The preview opens it. Leave it out when the app opens no port |
| `grading_tests` | no | Patterns of tests that the learner never sees. Only grading runs them |

A field that is not in this table is an error. The exact rules are in [`tools/schema/project.schema.json`](../tools/schema/project.schema.json).

## Patterns

Patterns follow the `.gitignore` rules and start from the project folder:

| Pattern | Matches |
|---|---|
| `src/` | Everything in the `src` folder at any depth |
| `*.py` | Every Python file in every folder |
| `/app.py` | Only `app.py` in the project folder |
| `src/*.py` | Python files directly in `src`, not in its subfolders |
| `src/**/*.py` | Python files in `src` and in all its subfolders |

Exceptions with `!` are not allowed. A pattern does not start with `#` and does not use `\` or `..`.

## Files that are always read-only

A learner can change a file only when `editable` matches it **and** no read-only rule matches it. The read-only rules are:

- the list in [`tools/schema/readonly.json`](../tools/schema/readonly.json): tests, test and build settings, lock files, the environment (`Dockerfile`, `.vscode/`), `project.yaml`, and `README.md`;
- `readonly_extra` and `grading_tests` of the project.

That JSON file is the only copy of the list. All tools read it.

## Commands

`.vscode/tasks.json` needs two labels, written exactly like this:

| Label | Rule |
|---|---|
| `run-project` | Starts the app. With `preview_port`, that port opens in 30 seconds or less. Without it, the command finishes without an error in 30 seconds or less, for example a command line app that prints a report. A library has nothing to start, so its command is `true` |
| `run-tests` | Runs all tests without a network in 120 seconds or less (aim for 30) and writes JUnit XML. It exits with an error when a test fails |

Cerberus supports a small part of the VS Code format:

- `label`, `type` (`shell` or `process`), `command`, `args`, and `options.cwd`;
- `dependsOn` with `dependsOrder` (`parallel` or `sequence`) for a task that only starts other tasks. Such a task has no `command`, and only one task can start the same task;
- the variable `${workspaceFolder}`. For a shell variable, write `$NAME`, not `${NAME}`;
- `detail`, `group`, `presentation`, `problemMatcher`, and `isBackground`, which Cerberus ignores.

Everything else is an error, also comments in the file. Labels that start with `cerberus-` are reserved.

## Servers

- A server listens on `0.0.0.0`, not on `127.0.0.1`. If not, the preview cannot reach it.
- A server always has a `preview_port` in `project.yaml`.
- A frontend calls its backend with a relative path, such as `/api/notes`, through the proxy of the dev server. In the browser, `localhost` is the computer of the learner, not the container.

## Dockerfile

- Install all dependencies at build time. The container has no network later.
- Use a normal user, not root.
- Have `patch`, `ls`, `grep`, `find`, and `cat` in the image.
- Pin the base image by digest, and exclude `.git` in `.dockerignore`.
- Keep the image at 2 GB or less, and aim for 1 GB.
- Keep secrets out of the image.

**The validator does not check these Dockerfile rules yet** ([story 2.2.3](https://github.com/gru13/Cerberus/issues/17)). Until then, the reviewer checks them.
