# Homebrew tap for amark

`amark.rb` is a binary formula: `brew install` downloads the standalone `amark`
binary from the GitHub release and installs it, so the user needs no Python.

## Publishing the tap

Homebrew has no central name reservation. You host a **tap** (a GitHub repo named
`homebrew-<name>`):

1. Create a repo `architecture-markup/homebrew-amark`.
2. Put this `amark.rb` in its `Formula/` directory.
3. Users install with:
   ```bash
   brew install architecture-markup/amark/amark
   ```

## Per release

After the release workflow publishes the binaries, update `amark.rb`:

- Set `version` to the new version.
- Update all three `url`s to the new tag.
- Paste the `sha256` values from the release assets `amark-macos-arm64.sha256`,
  `amark-linux-x64.sha256` and `amark-linux-arm64.sha256` into the matching
  `on_arm`/`on_intel` blocks.

Then run `brew audit --new amark` and `brew install --build-from-source ./amark.rb` to
test the formula locally.
