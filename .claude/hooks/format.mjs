// Tidies a file right after Claude edits it. Skips quietly when a tool is not installed yet.
import { readFileSync, existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";

const input = JSON.parse(readFileSync(0, "utf8"));
const file = input.tool_input?.file_path ?? "";
if (!existsSync(file)) process.exit(0);

function findUp(name) {
  for (let dir = dirname(file); ; dir = dirname(dir)) {
    if (existsSync(join(dir, name))) return dir;
    if (dir === dirname(dir)) return null;
  }
}

if (file.endsWith(".py")) {
  const root = findUp("pyproject.toml");
  if (root && existsSync(join(root, ".venv"))) {
    spawnSync("uv", ["run", "--no-sync", "ruff", "format", file], { cwd: root });
    const lint = spawnSync("uv", ["run", "--no-sync", "ruff", "check", "--fix", file], { cwd: root, encoding: "utf8" });
    if (lint.status === 1) {
      console.error(lint.stdout);
      process.exit(2);
    }
  }
} else if (/\.(ts|tsx|css)$/.test(file)) {
  const root = findUp("package.json");
  const bin = root && join(root, "node_modules/prettier/bin/prettier.cjs");
  if (bin && existsSync(bin)) spawnSync(process.execPath, [bin, "--write", file], { cwd: root });
}
