// When Claude wants to stop, run quick checks if code changed. If they fail, Claude keeps working once.
import { readFileSync, existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { join } from "node:path";

const input = JSON.parse(readFileSync(0, "utf8"));
if (input.stop_hook_active) process.exit(0); // never loop

const run = (cmd, args, cwd) => spawnSync(cmd, args, { cwd, encoding: "utf8", shell: process.platform === "win32" });
const root = run("git", ["rev-parse", "--show-toplevel"], input.cwd).stdout?.trim();
if (!root) process.exit(0);
const changed = run("git", ["status", "--porcelain", "-uall"], root).stdout ?? "";
const problems = [];

if (/\.py"?$/m.test(changed) && existsSync(join(root, "tests")) && existsSync(join(root, ".venv"))) {
  const r = run("uv", ["run", "--no-sync", "pytest", "-q", "-x"], root);
  if (r.status !== 0 && r.status !== 5) problems.push("Python tests failed.\n" + (r.stdout ?? "").slice(-2500)); // 5 means no tests yet
}
if (/\.tsx?"?$/m.test(changed) && existsSync(join(root, "frontend/node_modules"))) {
  const r = run("npm", ["run", "-s", "typecheck"], join(root, "frontend"));
  if (r.status !== 0) problems.push("Frontend type check failed.\n" + (r.stdout ?? "").slice(-2500));
}
if (problems.length) {
  console.error(problems.join("\n\n") + "\n\nFix this, or tell the user plainly what is still broken.");
  process.exit(2);
}
