"""Check the actual Git index, including files staged with git add -f."""
import re
import subprocess
from xml.etree import ElementTree as ET

ALLOWED = {
    ".gitignore", "README.md", "assets/portrait.svg", ".githooks/pre-commit",
    ".githooks/check.py", ".github/workflows/profile.yml",
}


def git(*args):
    return subprocess.check_output(["git", *args])


for entry in git("ls-files", "--stage", "-z").split(b"\0"):
    if not entry:
        continue
    info, name = entry.decode().split("\t", 1)
    mode, oid, stage = info.split()
    if name not in ALLOWED or mode not in {"100644", "100755"} or stage != "0":
        raise SystemExit(f"Unexpected file or mode in public profile: {name}")
    data = git("cat-file", "blob", oid)
    if len(data) > 65536 or b"\0" in data:
        raise SystemExit(f"Unexpected binary or large file: {name}")
    text = data.decode("utf-8")
    if re.search(r"data\s*:\s*image|;\s*base64,|[a-z]:[\\/]Users[\\/]|file:/{2}", text, re.I):
        raise SystemExit(f"Image payload or local path in {name}")
    if name.endswith(".svg"):
        allowed = {"svg", "title", "style", "rect", "g", "text", "path", "tspan"}
        for node in ET.fromstring(text).iter():
            if node.tag.removeprefix("{http://www.w3.org/2000/svg}") not in allowed:
                raise SystemExit("Unexpected portrait element")
            if any(k.lower().endswith("href") or k.lower().startswith("on") for k in node.attrib):
                raise SystemExit("Unexpected portrait reference")
        if re.search(r"url\s*\(|@import|<!DOCTYPE", text, re.I):
            raise SystemExit("Unexpected external portrait resource")
