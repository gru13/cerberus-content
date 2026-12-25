# Add a project or a bug

You need Git, Docker, and [uv](https://docs.astral.sh/uv/).

## Rules

| Rule | Checked by |
|---|---|
| One commit holds one bug (one folder in `issues/`) or one project change, never both | Review |
| One pull request closes one open GitHub issue. It can hold more than one bug, with one commit for each | GitHub check `linked-issue` (it looks for an open issue, not for only one) |
| Merge without squash, so that each bug keeps its own commit | Review |
| Commit title: `type : short summary`, for example `feat : add the lost-change bug to minidb` | Review |
| A changed project passes the validator before you commit | GitHub check `validate` |
| A bug folder has the right files, and its patch makes a test fail | Review |
| No keys, tokens, or passwords | Hook `pre-commit` (common key types only) |
| No commit on `main` and no push to `main` | Hooks `pre-commit` and `pre-push` |

"Review" means that no program checks the rule today. The hooks work only after you turn them on (step 1).

## Add a project

A project is always correct. Its bugs go in `issues/`, never in `projects/`.

1. **Make a branch.** Turn on the hooks one time in your clone.

   ```bash
   git config core.hooksPath .githooks
   git switch -c feat/my-project
   ```

2. **Copy the template.** The folder name is the permanent name of the project. Use lowercase letters, digits, and hyphens.

   ```bash
   cp -r projects/_template projects/my-project
   ```

3. **Change `project.yaml`.** Set `name` to the folder name. Then set the title, the description, and the other fields. Delete `preview_port` when your app opens no port.

4. **Add your code and tests.** Replace `src/` and `tests/`, and keep the other files of the template. When you need more Python packages than pytest, write `requirements.txt` again with exact versions and hashes. List all packages, for example:

   ```bash
   printf "pytest\nflask\n" | uv pip compile - --python-version 3.14 --generate-hashes -o requirements.txt
   ```

   Another language is fine. Then change the `Dockerfile` too.

5. **Check the two commands** in `.vscode/tasks.json`: `run-project` starts the app and `run-tests` runs the tests. A server listens on `0.0.0.0`. An app without a port prints its result and stops.

6. **Write a new `README.md`** for the learner: what the app does and where its parts are.

7. **Run the validator.** The first build downloads the base image, so it takes longer.

   ```bash
   uv run --project tools/validate validate projects/my-project
   ```

   The last line is `PASS` or `FAIL`. Each failed check says what is wrong. For a fast check without Docker, add `--static-only`.

8. **Open a pull request** that closes an open issue, for example `Closes #12`. The same validator runs there.

## Add a bug

The project must be on `main` first. Make one folder, `issues/<project>/<bug>/`, with a name in lowercase letters, digits, and hyphens. It has two files:

- `bug.patch`: the change that adds the bug. It applies cleanly to the project on `main`. It changes only files that a learner can edit, at most 3 files and 30 lines, and adds or deletes no file.
- `issue.yaml`: the title, the report (what the learner sees, not the cause), the category, the difficulty from 1 to 5, the hints, and the tests that fail.

Try the patch on a copy of the project, not in `projects/`. At least one test fails, and at most half of them. They fail on a wrong result, not on a syntax or import error. Without the patch, all tests pass.

All rules, with their reasons, are in [docs/project-contract.md](docs/project-contract.md).
