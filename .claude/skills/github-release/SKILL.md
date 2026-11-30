---
name: github-release
description: Create the GitHub release of a pushed version tag of sd-metrics-lib through the GitHub website in Chrome, with the notes of that version from README.md. Use when the user asks for the GitHub release of a version, or from the release skill.
argument-hint: VERSION
---

# GitHub release

Creates the GitHub release for tag `$ARGUMENTS` on github.com/clutcher/sd-metrics-lib. The `release` skill runs this as its last step; run it alone when only the GitHub release is missing.

## Format of every release

- Tag and title are the bare version, such as `7.1.1`, with no `v` prefix, because every earlier release uses that form.
- The notes are the lines under `### VERSION` in the "Version history" section of `README.md`, such as `+ (Feature) ...`, copied as they are.
- No files are attached, the release targets `main`, and it is neither a draft nor a pre-release, so GitHub marks it as the latest.

## Steps

1. Check that the tag is on GitHub with `git ls-remote --tags origin $ARGUMENTS`; stop and tell the user if it is missing, because a release made on the website would create the tag on the wrong commit.
2. Run `python3 .claude/skills/github-release/new_release_url.py $ARGUMENTS`. It prints the URL of the "new release" page with tag, title and notes filled in, or exits with an error when README.md has no notes for that version.
3. Load the `claude-in-chrome` skill, open that URL in a new tab, and read the page. If GitHub asks to sign in, stop and ask the user to sign in; never type credentials.
4. Check on the page that the tag field shows the existing tag, the title is the version, the notes match README.md, and "Set as a pre-release" is unchecked.
5. Show the user the tag, title and notes, and ask for an explicit yes before you click "Publish release", because the release is public and notifies watchers of the repository.
6. After publishing, open `https://github.com/clutcher/sd-metrics-lib/releases/tag/$ARGUMENTS` and confirm the release shows as "Latest".
