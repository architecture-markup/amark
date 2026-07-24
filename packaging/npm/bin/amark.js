#!/usr/bin/env node
"use strict";

// Launcher: exec the platform binary that postinstall (install.js) placed here,
// forwarding all arguments and the exit code.
const { spawnSync } = require("child_process");
const path = require("path");

const binary = path.join(
  __dirname,
  process.platform === "win32" ? "amark.exe" : "amark"
);

const result = spawnSync(binary, process.argv.slice(2), { stdio: "inherit" });

if (result.error) {
  console.error("amark: could not run the binary - try reinstalling.", result.error.message);
  process.exit(1);
}
process.exit(result.status === null ? 1 : result.status);
