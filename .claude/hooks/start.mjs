// Tells Claude which phase we are in when a session starts.
import { readFileSync } from "node:fs";
import { join } from "node:path";
try {
  const text = readFileSync(join(process.env.CLAUDE_PROJECT_DIR ?? ".", "PROGRESS.md"), "utf8");
  console.log("Project progress so far\n\n" + text);
} catch {
  console.log("PROGRESS.md is missing. Create it before starting work.");
}
