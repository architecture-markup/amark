#!/usr/bin/env node
"use strict";

// postinstall: download the standalone `amark` binary for this platform and
// architecture from the matching GitHub release and verify its SHA-256. The
// checksums below are the trust anchor - the npm package pins them, so update
// them for each release from the release's amark-<os>-<arch>.sha256 assets.
const https = require("https");
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const VERSION = require("./package.json").version;
const BASE = `https://github.com/architecture-markup/amark/releases/download/v${VERSION}`;

// Keyed by `${process.platform}-${process.arch}`: an arm64 Mac must not be
// handed an x64 binary, which a platform-only key would have done.
const ASSETS = {
  "win32-x64":   { file: "amark-windows-x64.exe",   sha256: "REPLACE_WITH_WINDOWS_X64_SHA256" },
  "win32-arm64": { file: "amark-windows-arm64.exe", sha256: "REPLACE_WITH_WINDOWS_ARM64_SHA256" },
  "darwin-arm64":{ file: "amark-macos-arm64",       sha256: "REPLACE_WITH_MACOS_ARM64_SHA256" },
  "linux-x64":   { file: "amark-linux-x64",         sha256: "REPLACE_WITH_LINUX_X64_SHA256" },
  "linux-arm64": { file: "amark-linux-arm64",       sha256: "REPLACE_WITH_LINUX_ARM64_SHA256" },
};

const target = `${process.platform}-${process.arch}`;
const asset = ASSETS[target];
if (!asset) {
  console.error(
    `amark: no prebuilt binary for "${target}".\n` +
    `Supported: ${Object.keys(ASSETS).join(", ")}.\n` +
    `Install from source instead: pip install amark`
  );
  process.exit(1);
}

const dest = path.join(__dirname, "bin", process.platform === "win32" ? "amark.exe" : "amark");

function fetch(url, cb, redirects = 0) {
  https
    .get(url, (res) => {
      if ([301, 302, 303, 307, 308].includes(res.statusCode)) {
        res.resume();
        if (redirects > 5) return cb(new Error("too many redirects"));
        return fetch(res.headers.location, cb, redirects + 1);
      }
      if (res.statusCode !== 200) return cb(new Error(`HTTP ${res.statusCode} for ${url}`));
      cb(null, res);
    })
    .on("error", cb);
}

fs.mkdirSync(path.dirname(dest), { recursive: true });

fetch(`${BASE}/${asset.file}`, (err, res) => {
  if (err) {
    console.error("amark: download failed -", err.message);
    process.exit(1);
  }
  const hash = crypto.createHash("sha256");
  const out = fs.createWriteStream(dest);
  res.on("data", (chunk) => hash.update(chunk));
  res.pipe(out);
  out.on("finish", () => {
    const digest = hash.digest("hex");
    const expected = asset.sha256;
    // Fail closed: a missing/placeholder checksum means this package was published
    // without pinning the release binary - refuse rather than trust it silently.
    if (!expected || expected.startsWith("REPLACE")) {
      fs.unlinkSync(dest);
      console.error(
        `amark: no pinned SHA-256 for ${asset.file}; refusing to install an ` +
        `unverified binary. Please report this at ` +
        `https://github.com/architecture-markup/amark/issues.`
      );
      process.exit(1);
    }
    if (digest !== expected) {
      fs.unlinkSync(dest);
      console.error(`amark: checksum mismatch (expected ${expected}, got ${digest}).`);
      process.exit(1);
    }
    if (process.platform !== "win32") fs.chmodSync(dest, 0o755);
    console.log(`amark ${VERSION} installed (${asset.file}).`);
  });
});
