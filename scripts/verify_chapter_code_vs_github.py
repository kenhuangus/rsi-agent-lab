#!/usr/bin/env python3
"""Check that every code listing in the live chapter Google Docs appears verbatim in GitHub.

Rule: Google Docs are the source of truth for chapter text; the GitHub repo
(origin/main, not the working tree) is the source of truth for code. A listing
passes when every non-blank line of the listing exists, whitespace-normalised,
in one tracked source file. ASCII diagrams and shell commands are skipped.

Usage: python scripts/verify_chapter_code_vs_github.py [--ref origin/main] [--show N]
Exit code 1 when any listing drifts from GitHub.
"""
from __future__ import annotations
import argparse, difflib, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

import docx
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
SHELL = re.compile(r"^(python|pytest|pip|uv|cd|git|export|curl|bash|\$|#!)", re.I)
EXT = (".py", ".json", ".yaml", ".yml", ".toml")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout


def repo_lines(ref: str) -> dict[str, list[str]]:
    out = {}
    for path in git("ls-tree", "-r", "--name-only", ref).splitlines():
        if path.endswith(EXT) and not path.startswith(("docs/", "manuscript/", "tmp/")):
            out[path] = [norm(l) for l in git("show", f"{ref}:{path}").splitlines() if norm(l)]
    return out


def listings(path: Path) -> list[list[str]]:
    blocks, cur = [], []
    for p in docx.Document(str(path)).paragraphs:
        ppr = p._p.find(qn("w:pPr"))
        if ppr is not None and ppr.find(qn("w:shd")) is not None and p.text.strip():
            cur.append(norm(p.text))
            continue
        if cur:
            blocks.append(cur)
            cur = []
    return blocks + ([cur] if cur else [])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--show", type=int, default=0, help="print N drifting listings with nearest repo lines")
    a = ap.parse_args()

    ids = json.loads((ROOT / "docs" / "GDOC_IDS.json").read_text(encoding="utf-8"))["chapters"]
    gws = shutil.which("gws") or "gws.cmd"
    repo = repo_lines(a.ref)
    sets = {k: set(v) for k, v in repo.items()}
    drift = 0
    shown = 0
    with tempfile.TemporaryDirectory() as tmp:
        for ch, fid in sorted(ids.items(), key=lambda kv: int(kv[0])):
            name = f"ch{int(ch):02d}.docx"
            params = json.dumps({"fileId": fid, "mimeType": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"})
            subprocess.run([gws, "drive", "files", "export", "--params", params, "-o", name], cwd=tmp, check=True, capture_output=True)
            ok = bad = skipped = 0
            for ls in listings(Path(tmp) / name):
                if all(l.startswith(("+", "|")) or set(l) <= set("+-| ") for l in ls) or SHELL.match(ls[0]):
                    skipped += 1
                    continue
                best, score = None, 0.0
                for k, s in sets.items():
                    h = sum(1 for l in ls if l in s) / len(ls)
                    if h > score:
                        best, score = k, h
                if score >= 0.99:
                    ok += 1
                    continue
                bad += 1
                if shown < a.show:
                    shown += 1
                    print(f"\nChapter {int(ch)}: listing starting '{ls[0][:70]}' vs {best} ({score:.0%} of lines found)")
                    for l in [x for x in ls if x not in sets.get(best, set())][:4]:
                        near = difflib.get_close_matches(l, repo.get(best, []), n=1, cutoff=0.6)
                        print(f"   doc : {l[:100]}\n   repo: {near[0][:100] if near else '(no similar line)'}")
            drift += bad
            print(f"Chapter {int(ch):2d}: verbatim={ok} drifting={bad} skipped(diagram/shell)={skipped}")
    print(f"\n{drift} listing(s) differ from {a.ref}")
    return 1 if drift else 0


if __name__ == "__main__":
    sys.exit(main())
