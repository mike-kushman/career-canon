import { existsSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { spawnSync } from "node:child_process";

const bundledPython = join(
  homedir(),
  ".cache",
  "codex-runtimes",
  "codex-primary-runtime",
  "dependencies",
  "python",
  "bin",
  "python3",
);

const python = process.env.PYTHON
  ?? (existsSync(bundledPython) ? bundledPython : "python3");
const result = spawnSync(python, ["scripts/build_pdf.py", ...process.argv.slice(2)], {
  stdio: "inherit",
});

if (result.error) {
  console.error(
    "Could not start Python. Install the packages in requirements-pdf.txt and retry.",
  );
  process.exit(1);
}
process.exit(result.status ?? 1);
