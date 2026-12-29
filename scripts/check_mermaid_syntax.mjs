import fs from "node:fs";
import path from "node:path";

import mermaid from "mermaid";


const rawArgs = process.argv.slice(2);
const fromStdin = rawArgs[0] === "--stdin";
const inputFiles = fromStdin ? [rawArgs[1] ?? "<stdin>"] : rawArgs;

if (inputFiles.length === 0) {
  console.error("Usage: node scripts/check_mermaid_syntax.mjs <file.mmd> [...]");
  process.exit(2);
}

let failed = false;

for (const inputFile of inputFiles) {
  const filePath = fromStdin
    ? path.resolve(inputFile)
    : path.resolve(inputFile);
  try {
    const source = fromStdin
      ? fs.readFileSync(0, "utf8")
      : fs.readFileSync(filePath, "utf8");
    const result = await mermaid.parse(source);
    for (const warning of result.warnings ?? []) {
      console.error(`Mermaid warning in ${filePath}: ${warning}`);
    }
    console.log(`Mermaid syntax OK: ${filePath}`);
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    console.error(`Mermaid syntax check failed for ${filePath}:\n${message}`);
    failed = true;
  }
}

process.exitCode = failed ? 1 : 0;
