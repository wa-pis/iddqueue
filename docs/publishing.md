# PyPI Trusted Publishing

The public GitHub release is available at
[v0.14.0](https://github.com/wa-pis/iddqueue/releases/tag/v0.14.0).
The manual [publish workflow](https://github.com/wa-pis/iddqueue/blob/main/.github/workflows/publish.yml) uploads those
exact wheel/sdist files, after checking the recorded candidate SHA and fixed
SHA256 hashes. It does not rebuild the candidate or need a stored API token.

0.14.0 was published on [PyPI](https://pypi.org/project/iddqueue/0.14.0/)
on 2026-12-30 through the successful
[OIDC workflow](https://github.com/wa-pis/iddqueue/actions/runs/52794692183).
Both downloaded PyPI files match the verified local and GitHub asset hashes.
Six fresh index installations passed on Python 3.10/3.15 across the base,
monitoring and SQLAlchemy profiles, including metadata/CLI, license, SQL
resources and dependency checks. Installed quickstart and async transaction
recipes passed on both Python versions. Earlier releases remain available.
The trusted publisher is configured; do not add it again or rerun the same
immutable release upload. For a new release, prepare a verified candidate and
update the workflow's version, candidate SHA and hashes first.

## Initial setup reference

The following records the setup used for the first upload. To configure a new
project, sign into [PyPI Publishing](https://pypi.org/manage/account/publishing/)
and add a pending GitHub publisher:

| Field | Value |
| --- | --- |
| PyPI project name | `iddqueue` |
| GitHub owner | `wa-pis` |
| Repository name | `iddqueue` |
| Workflow filename | `publish.yml` |
| Environment name | `pypi` |

If you already own the PyPI project, add the same publisher in its project
Publishing settings instead. Set Environment name to `pypi` to restrict the publisher
to that environment rather than allowing any environment. A pending publisher creates the project on first
successful upload; it does not reserve the name beforehand.

After registration, use the version-specific procedure below. The existing
IDDQueue publisher is already configured. Do not treat workflow preparation
or a queued job as successful publication. Do not paste API tokens into issues
or chat. This workflow is scoped to the exact configured release; a future
version needs its own verified candidate and hashes.

References: [PyPI pending publishers](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/),
[uv publishing](https://docs.astral.sh/uv/guides/package/).

## Publish a future verified candidate manually

1. Obtain publication authorization and select a new version. Check GitHub and
   PyPI for an existing tag, release or version before creating anything. If a
   previous upload has an unknown outcome, inspect its run and the registry
   before considering another attempt; never reupload an existing immutable
   version blindly.
2. Complete the [release checks](release.md) on dedicated PostgreSQL. Sign and
   push the candidate to `main`; wait for every matrix job and Documentation
   to succeed on that exact SHA. Record the verified wheel,
   sdist and their SHA256 values.
3. Create and verify a signed version tag pointing to that candidate. After
   pushing it, verify the remote tag's peeled commit SHA and wait for every
   tag matrix job to succeed. Do not move an existing release tag.
4. Create a draft GitHub Release for that tag and attach the exact wheel,
   sdist and `SHA256SUMS`. Download the draft assets into a fresh directory
   and compare their bytes/hashes with the checked local files. Verify the
   release target, signed tag and remote peeled SHA again, then publish the
   release; mark prerelease only for an RC.
5. Pin `publish.yml` to the version, candidate SHA and hashes; sign, commit and
   push it to `main`. Keep manual dispatch, the main-only guard, existing `pypi`
   environment, read-only contents and job-only OIDC permission. Wait for all
   matrix jobs, Documentation and audit on this publisher commit. Check the
   remote workflow against the reviewed file.
6. Recheck that the PyPI version is absent and the release/tag/assets still
   match. Dispatch **Publish to PyPI** once on `main`. If the result is unknown,
   read the workflow logs and registry state before retrying. Both asset
   validation and OIDC publication must actually succeed.
7. Check PyPI metadata and download both registry files; compare their bytes
   and SHA256 with the verified GitHub/local artifacts. Install the exact
   version from the real index in fresh environments outside checkout, check
   metadata/CLI, dependencies, license and SQL resources, and run installed
   quickstart/async recipes on dedicated PostgreSQL. Record actual acceptance
   results in OpenSpec before closing the change.

## Run and inspect publication through commands

Only after completing the candidate, tag, asset and publisher CI checks above:

```sh
gh workflow run publish.yml --repo wa-pis/iddqueue --ref main
gh run list --repo wa-pis/iddqueue --workflow publish.yml --limit 5
# Replace RUN_ID with the run just dispatched.
gh run watch RUN_ID --repo wa-pis/iddqueue --exit-status
```

Use the new version in the final clean-install check:

```sh
uv venv /tmp/iddqueue-release-check
uv --no-cache pip install --python /tmp/iddqueue-release-check/bin/python \
  --index-url https://pypi.org/simple \
  "iddqueue[binary]==NEW_VERSION"
uv pip check --python /tmp/iddqueue-release-check/bin/python
/tmp/iddqueue-release-check/bin/iddqueue --version
```

`RUN_ID` and `NEW_VERSION` are placeholders, not literal arguments. Publication
needs the maintainer's authorization; preparing documentation does not publish
a new version.
