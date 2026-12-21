// Stops a few costly mistakes before they happen. It is a safety net, not a security wall.
import { readFileSync } from "node:fs";

function stop(reason) {
  console.error("Blocked. " + reason);
  process.exit(2);
}

let input;
try {
  input = JSON.parse(readFileSync(0, "utf8"));
} catch {
  stop("The guard could not read the request.");
}
const { tool_name: tool, tool_input: args = {} } = input;

if (tool === "Bash") {
  const cmd = args.command ?? "";
  if (/\b(curl|wget|aws|gsutil)\b/.test(cmd) && /\.nc\b/.test(cmd))
    stop("Forecast files are about 4.7 GB. Use pipeline/forecast.py, which reads only the UK part.");
  if (/\bgit\s+push\b.*(--force\b|\s-f\b)/.test(cmd)) stop("Force push is not allowed in this project.");
  if (/\brm\s+-\w*[rR]\w*\s+(-\w+\s+)*["']?(\/|~|\.|\*|\.\/|\.git|data)\/?["']?(\s|;|&|$)/.test(cmd))
    stop("That would delete too much. Name the exact folder, or ask the user.");
  if (/>\s*["']?(\.\/)?data\/latest\.json/.test(cmd)) stop("Only pipeline/build.py writes data/latest.json.");
} else {
  const path = (args.file_path ?? "").replace(/[\\/]+/g, "/");
  const text = args.content ?? args.new_string ?? "";
  if (/(^|\/)data\/latest\.json$/.test(path)) stop("Only pipeline/build.py writes data/latest.json.");
  if (/(^|\/)\.env(\.(?!example$)[^/]*)?$/.test(path)) stop("The user edits .env, not Claude. Update .env.example instead.");
  if (/\b(sk-[\w-]{20,}|ghp_\w{30,}|github_pat_\w{30,}|AKIA[0-9A-Z]{16})\b/.test(text))
    stop("This looks like a secret key. This project needs no keys.");
}
