const fs = require("fs");
const html = fs.readFileSync("hello-world/index.html", "utf8");
const checks = ["Hello World", "Global Health TRE", "dev", "__GIT_SHA__"];
for (const text of checks) {
  if (!html.includes(text)) {
    console.error("missing:", text);
    process.exit(1);
  }
}
console.log("hello-world page contains required text");
