# cerberus-content

The projects that learners debug in [Cerberus](https://github.com/gru13/Cerberus).

Each project in `projects/` is correct: it builds, and all its tests pass. The bugs are patches in `issues/`. Do not put a bug, or a note about one, in `projects/`, because learners see that folder. This repository is public, so `issues/` shows the answers to everyone. Try a bug in Cerberus before you read its folder.

A merge to `main` publishes a project. Cerberus then builds it as a new version, named by the commit.

## Layout

| Path | Contents |
|---|---|
| `projects/<name>/` | One project for each folder. The folder name is the permanent name: lowercase letters, digits, and hyphens |
| `projects/_template/` | A small working project to copy |
| `issues/<name>/<bug>/` | One bug of a project: `issue.yaml` and `bug.patch`. It never goes into an image |
| `tools/schema/` | The rules for `project.yaml`, and the list of files that a learner can never edit |
| `tools/validate/` | The validator: it checks one project and prints pass or fail |
| `docs/` | The project contract, in words |
| `.github/workflows/` | `linked-issue.yml` checks the issue link; `validate.yml` runs the validator |
| `tools/changed-projects.sh` | Finds the projects that a pull request changes |
| `.githooks/` | Local checks before a commit and a push |

To add a project or a bug, follow [CONTRIBUTING.md](CONTRIBUTING.md). The short form: one bug or one project change for each commit, and one GitHub issue for each pull request.

## Use it for an exam

Make your own private repository with the same layout, and put your projects and bugs there. Do not fork this one: on GitHub, a fork of a public repository is public. Then give your Cerberus server the address (`CERBERUS_CONTENT_URL`) and a read-only token (`CERBERUS_CONTENT_TOKEN`). Do not give the token to the learners.

## Safety rules

- `main` changes only through a pull request. The owner reviews and merges.
- Each pull request closes an open issue: `Closes #12` for an issue here, or `Closes gru13/Cerberus#11` for a story in the platform repository.
- Never commit a secret. The hooks look for common keys and secret files.

Turn on the hooks one time in each clone:

```bash
git config core.hooksPath .githooks
```

The code style and the commit style are the same as in Cerberus: [code-style.md](https://github.com/gru13/Cerberus/blob/main/docs/code-style.md) and [commit-style.md](https://github.com/gru13/Cerberus/blob/main/docs/commit-style.md).
