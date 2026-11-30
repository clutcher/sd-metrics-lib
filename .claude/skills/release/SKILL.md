---
name: release
description: Release a new version of sd-metrics-lib with its release commit, tests, build, twine check, push with tag, PyPI upload and GitHub release. Use when the user asks to release or publish a version; start it only on that request, never on your own initiative.
argument-hint: VERSION
---

# Release

Releases version `$ARGUMENTS` of sd-metrics-lib. Every step that leaves this machine waits for an explicit yes from the user, because a pushed tag, a PyPI upload and a GitHub release are public and a PyPI version can never be uploaded again.

## 1. Preconditions

Stop and tell the user when any of these fails:

- The branch is `main`, the working tree is clean, and `git fetch origin` shows `main` is not behind `origin/main`.
- The tag `$ARGUMENTS` exists neither locally (`git tag -l $ARGUMENTS`) nor on GitHub (`git ls-remote --tags origin $ARGUMENTS`).
- PyPI has no such version: `curl -s -o /dev/null -w '%{http_code}' https://pypi.org/pypi/sd-metrics-lib/$ARGUMENTS/json` prints `404`.

## 2. Release commit

Skip this step when `version` in `pyproject.toml` is already `$ARGUMENTS` and `README.md` has a `### $ARGUMENTS` entry under "Version history".

Otherwise draft the changelog entry from `git log <previous tag>..HEAD`, one line per user-visible change in the form `+ (Feature) ...`, `+ (Bug Fix) ...`, `+ (Breaking) ...`, `+ (Refactor) ...` or `+ (Docs) ...`, and show it to the user before you write it. Then set `version` in `pyproject.toml`, add the entry as the first `### $ARGUMENTS` section under "Version history", and commit both files as `build: version $ARGUMENTS release`. The release commit is the last commit of the release, so it holds only the version and the changelog.

## 3. Tools and tests

All commands run in the project virtual environment `.venv`, which is git-ignored, because the system Python refuses `pip install` and the tests need both provider extras. Upgrade the release tools on every release, then run the tests:

```bash
test -d .venv || python3 -m venv .venv
.venv/bin/python -m pip install -q --upgrade pip build twine
.venv/bin/python -m pip install -q -e '.[jira,azure]' pytest
.venv/bin/python -m pytest -q tests
```

Stop on any failure.

## 4. Build and check

Build into a folder of its own, so that the artifacts of earlier versions in `dist/` are never uploaded again:

```bash
.venv/bin/python -m build --outdir dist/$ARGUMENTS
.venv/bin/twine check --strict dist/$ARGUMENTS/*
```

Check that the folder holds exactly `sd_metrics_lib-$ARGUMENTS.tar.gz` and `sd_metrics_lib-$ARGUMENTS-py3-none-any.whl`, and that `unzip -p dist/$ARGUMENTS/*.whl '*/METADATA' | head -25` shows the expected version, Requires-Python and project URLs.

## 5. Review before going public

Start 1 fresh `general-purpose` agent, so the check is not anchored on the work of this session. Give it the range `origin/main..HEAD`, the built files in `dist/$ARGUMENTS/`, and these questions, and ask it to report each finding with its file and line and to change nothing:

- Security: does any commit, the sdist or the wheel hold a secret, token, password, private URL or personal data such as an email address outside `pyproject.toml` authors, or a file that does not belong in a public package?
- Docs: do `README.md` (API reference, public imports, examples, supported environments, version history) and `CLAUDE.md` match the code at `HEAD`, including every public class and constructor parameter the range changed?
- Release: do the version in `pyproject.toml`, the `### $ARGUMENTS` changelog entry and the built file names agree?

Show the user every finding. Fix the confirmed ones in the commit they belong to, and rerun steps 3 and 4 when a fix touched code, packaging or `README.md`, because the README is the long description inside the built files.

## 6. Push and tag

Show the user the commits that `git log --oneline origin/main..HEAD` lists and the tag to be created, and ask for an explicit yes. Then:

```bash
git tag $ARGUMENTS
git push origin main $ARGUMENTS
```

The tag is lightweight and named by the bare version, like every earlier tag.

## 7. PyPI upload

Show the user the 2 files in `dist/$ARGUMENTS/` and ask for an explicit yes, then run:

```bash
.venv/bin/twine upload --non-interactive --disable-progress-bar dist/$ARGUMENTS/*
```

The token comes only from `~/.pypirc` in the user's home folder, outside the repository, so it can never be committed. Never type, ask for, read or echo the token. When `~/.pypirc` is missing, ask the user to create it in their own editor with this content and `chmod 600 ~/.pypirc`, then continue:

```ini
[pypi]
username = __token__
password = <PyPI API token, starting with pypi->
```

After the upload, check that `https://pypi.org/pypi/sd-metrics-lib/$ARGUMENTS/json` returns the version, and show the user `https://pypi.org/project/sd-metrics-lib/$ARGUMENTS/`.

## 8. GitHub release

Follow `.claude/skills/github-release/SKILL.md` with version `$ARGUMENTS`.

## 9. Clean up build output

Only after step 7 confirmed the version on PyPI, because then every older built file is also on PyPI and nothing is lost. List what will go, then delete only these build outputs, all git-ignored: every `*.whl` and `*.tar.gz` in `dist/` and every folder of another version in `dist/`, the `build/` folder, and `sd_metrics_lib.egg-info/`. Keep `dist/$ARGUMENTS/` and `.venv/`, which the next release reuses. Leave anything else in `dist/` in place and name it to the user.
