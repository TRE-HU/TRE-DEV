"""Check that the Hello World page has the assignment-required text."""

from pathlib import Path

html = Path(__file__).with_name("index.html").read_text(encoding="utf-8")
required = ["Hello World", "Global Health TRE", "dev", "__GIT_SHA__"]

for text in required:
    if text not in html:
        raise SystemExit(f"missing: {text}")

print("hello-world page contains required text")
