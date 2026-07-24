# Security Policy

## Reporting a vulnerability

Please report security issues privately to **securityweb@wolfberry.se** (or via GitHub's
"Report a vulnerability" under the Security tab). Do not open a public issue for a
suspected vulnerability.

Include: a description, affected version/commit, steps to reproduce, and impact.
We aim to acknowledge within a few business days.

## Scope and trust model

- **`amark` executes no repository content.** It reads files as data, parses YAML
  with a safe, alias-rejecting loader, makes no network calls, does not follow
  symbolic links, and bounds the file size it will read. Scanning a repository does
  not run its code.
- The **build/release tooling** (`scripts/`) runs `pip`, PyInstaller and `git`.
  Release assets are built and uploaded only by CI from a pushed tag.

## Supply-chain hardening

- Python dependencies, including the build toolchain, are pinned to exact
  versions with SHA-256 hashes (`requirements-*.txt`, installed with
  `--require-hashes`, and packages are built without build isolation).
- GitHub Actions are pinned to commit SHAs, the Docker base image to a digest.
  Updates are adopted only after a 7-day cooldown.
- Release jobs that publish binaries and the container image run only for `v*`
  tags and wait for approval in the `release` environment. PyPI uploads use
  Trusted Publishing (no token).
- Each binary ships with a `.sha256` file and a CycloneDX SBOM. The checksum only
  detects a corrupted download: it comes from the same place as the binary and is
  not a signature, so it does not prove who built the file.
- Each binary and the container image carry a signed build provenance
  attestation. It proves that the release workflow in this repository built the
  file from a given commit.

## Verifying a download

With the [GitHub CLI](https://cli.github.com/):

```bash
gh attestation verify amark-linux-x64 --repo architecture-markup/amark
gh attestation verify oci://ghcr.io/architecture-markup/amark:<version> --repo architecture-markup/amark
```

The command fails if the file was not built by this repository's workflow.
To check only that the download is intact, compare it with the `.sha256` file:
`sha256sum -c amark-linux-x64.sha256` (macOS: `shasum -a 256 -c`).

The macOS and Windows binaries are not code-signed yet, so Gatekeeper and
SmartScreen may warn on first run.
