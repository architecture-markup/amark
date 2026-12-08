# @architecture-markup/amark (npm wrapper)

Installs the standalone `amark` CLI (Architecture Markup) with **no Python
required**. On install it downloads the platform binary from the GitHub release,
verifies its SHA-256, and exposes the `amark` command.

The unscoped name `amark` on npm belongs to an unrelated package, so this
wrapper is published under the `architecture-markup` scope:

```bash
npm install -g @architecture-markup/amark
```

The command is still `amark`.

- Project & docs: <https://github.com/architecture-markup/amark>
- License: MIT

## Publishing

1. This package version must match a published GitHub release (`v<version>`) that
   contains `amark-windows-x64.exe`, `amark-windows-arm64.exe`, `amark-macos-arm64`,
   `amark-linux-x64`, and `amark-linux-arm64`.
2. Paste the SHA-256 of each asset (from the release's `amark-<os>-<arch>[.exe].sha256`
   files) into `install.js`'s `ASSETS` table. The installer checks each download against it.
3. `npm publish` from `packaging/npm/`. It needs the npm organisation
   `architecture-markup`. `publishConfig` makes the scoped package public.

> `postinstall` scripts are blocked in some hardened environments. Those users can
> use the standalone binary or the PyPI package instead.
