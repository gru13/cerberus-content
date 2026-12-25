# Add a project

You need Git, Docker, and [uv](https://docs.astral.sh/uv/). Every project here is correct: do not add a bug.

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

All rules, with their reasons, are in [docs/project-contract.md](docs/project-contract.md).
