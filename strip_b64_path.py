#!/usr/bin/env python3
"""Remove only the Base64-in-URL-path combinations from GoTestWAF test cases.

Usage: python3 strip_b64_path.py testcases testcases-nob64path

Each test case sends every payload x encoder x placeholder, so a file that has
both a Base64 encoder and the URLPath placeholder is split in two:
  name.yml      non-Base64 encoders, all placeholders
  name-b64.yml  Base64 encoders, all placeholders except URLPath
Payloads are copied as text, untouched.
"""
import re, shutil, sys
from pathlib import Path

B64 = {"Base64", "Base64Flat"}
KEY = re.compile(r"^([A-Za-z_]+):")
ITEM = re.compile(r"^\s*-\s*[\"']?([A-Za-z0-9]+)[\"']?\s*$")

def blocks(lines):
    """Split a file into [key, lines] chunks on top-level keys."""
    out = [[None, []]]
    for line in lines:
        m = KEY.match(line)
        if m:
            out.append([m.group(1), [line]])
        else:
            out[-1][1].append(line)
    return out

def render(chunks, drop):
    """Rebuild the file, dropping list items named in drop[key]."""
    text = []
    for key, lines in chunks:
        for line in lines:
            m = ITEM.match(line)
            if key in drop and m and m.group(1) in drop[key]:
                continue
            text.append(line)
    return "".join(text)

def names(chunks, key):
    return [m.group(1) for k, ls in chunks if k == key for l in ls if (m := ITEM.match(l))]

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
if dst.exists():
    sys.exit(f"{dst} already exists; remove it or pick another name")
shutil.copytree(src, dst)

changed = 0
for f in sorted(dst.rglob("*.y*ml")):
    chunks = blocks(f.read_text(encoding="utf-8").splitlines(keepends=True))
    enc, ph = names(chunks, "encoder"), names(chunks, "placeholder")
    b64 = [e for e in enc if e in B64]
    if not b64 or "URLPath" not in ph:
        continue
    plain = [e for e in enc if e not in B64]
    other_ph = [p for p in ph if p != "URLPath"]
    f.unlink()
    if plain:
        f.write_text(render(chunks, {"encoder": B64}), encoding="utf-8")
    if other_ph:
        f.with_name(f"{f.stem}-b64{f.suffix}").write_text(
            render(chunks, {"encoder": set(plain), "placeholder": {"URLPath"}}), encoding="utf-8")
    changed += 1
    print(f"split {f.relative_to(dst)}")
print(f"{changed} file(s) changed; output in {dst}")
