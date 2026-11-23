#!/usr/bin/env python3
"""Turn Markdown exports of the Claude Docs in this project into repo files.

Usage (from the repo root):
    python3 tools/convert_docs.py            # reads incoming/*.md, writes docs/*.md
    python3 tools/convert_docs.py --strict   # exit 1 if any cross-doc link is left unmapped

How to get the input: open each doc in Claude, use its Export menu, choose
Markdown, and save the file into incoming/. File names do not matter; each file
is matched to its doc by the first "# " heading.

What it does:
  1. Matches each export to a doc in REGISTRY below (by title).
  2. Rewrites links to https://claude.ai/artifact/<id> into relative links to the
     matching file in docs/. A #fragment is kept.
  3. Applies the patterns in tools/redactions.json (a list of
     {"file": "...", "find": "...", "replace": "..."}), so a redaction survives
     re-export. Every hit is reported.
  4. Adds a one-line comment at the top naming the cloud doc the file came from.
  5. Reports links to claude.ai that are not in the registry and flags lines that
     contain words from SENSITIVE_HINTS for a manual read.

The registry lists the doc URLs as they appear in the cloud. Update it when a
doc is added.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INCOMING = ROOT / "incoming"
DOCS = ROOT / "docs"
REDACTIONS = ROOT / "tools" / "redactions.json"

# short id (as in the claude.ai/artifact/<id> URL), file name, title (first heading)
REGISTRY = [
    ("1fNvU1WxbsDSTXDJrbFG7n", "research-plan.md",
     "Research plan: Frame Transactions (EIP-8141) on Rootstock"),
    ("VbXG4HwhRCTyJq5XfNjjzw", "hypothesis-log.md",
     "Hypothesis log: frame transactions on Rootstock"),
    ("K5wNtjSX5k13ypHKxg84NF", "draft-rskip-frame-transactions.md",
     "Draft RSKIP: Frame Transactions (EIP-8141 on Rootstock)"),
    ("CMfnLeh3mwBjymgACso4i7", "ws2-deviation-register.md",
     "Deviation register: EIP-8141 on Rootstock (WS2)"),
    ("NenXLYiX19fTJdCWJfUQoe", "ws3-fee-and-gas-model.md",
     "Fee and gas model for frame transactions on Rootstock (WS3)"),
    ("JC1MBz89NkpELFk3JSRs7f", "ws4-receipts-transfer-logs-introspection.md",
     "Receipts, transfer logs and introspection for frame transactions (WS4)"),
    ("JGaSCPC2kjKCiTUD2hQfU7", "ws5-mempool-and-dos-policy.md",
     "Mempool and DoS policy for frame transactions on Rootstock (WS5)"),
    ("4oR2iqMH1BF53Dsh8tSBs2", "ws6-ws9-existing-work-and-use-cases.md",
     "Existing Rootstock work and use cases for frame transactions (WS9, WS6)"),
    ("PeVzVv9C5btrg15MsWsRZ1", "ws7-eip-gaps.md",
     "Gaps in EIP-8141 found from the Rootstock work (WS7, internal)"),
    ("8WttgnmskRmqxRqnGcpsbU", "ws8-bridge-and-sender-identity-audit.md",
     "Bridge and sender identity audit for frame transactions (WS8)"),
    ("M3wdP8p3M8XdAjzdwdTMDW", "bridge-team-brief.md",
     "Brief for the Bridge team: HSM refusals and the federation node"),
]

# Patterns that should make a human look at a line before the repo is shared.
# They live in tools/sensitive_hints.local (one regular expression per line,
# ignored by git), so the repo itself never spells them out.
HINTS_FILE = ROOT / "tools" / "sensitive_hints.local"
SENSITIVE_HINTS = (
    [l.strip() for l in HINTS_FILE.read_text().splitlines() if l.strip()]
    if HINTS_FILE.exists() else []
)

BY_ID = {r[0]: r for r in REGISTRY}
BY_TITLE = {r[2].strip().lower(): r for r in REGISTRY}
LINK = re.compile(r"https://claude\.ai/(?:code/)?artifact/([A-Za-z0-9_\-]+)(#[A-Za-z0-9_\-]+)?")


def first_heading(text):
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return None


def match_doc(title):
    if title is None:
        return None
    key = title.strip().lower()
    if key in BY_TITLE:
        return BY_TITLE[key]
    # Some exporters drop the colon; compare with punctuation removed.
    flat = re.sub(r"[^a-z0-9]+", " ", key).strip()
    for t, rec in BY_TITLE.items():
        if re.sub(r"[^a-z0-9]+", " ", t).strip() == flat:
            return rec
    return None


def repoint(text, unmapped):
    def sub(m):
        slug, frag = m.group(1), m.group(2) or ""
        rec = BY_ID.get(slug)
        if rec is None and len(slug) > 22:      # title-prefixed form: <title>-<id>
            rec = BY_ID.get(slug[-22:])
        if rec is None:
            unmapped.append(m.group(0))
            return m.group(0)
        return rec[1] + frag
    return LINK.sub(sub, text)


def main():
    strict = "--strict" in sys.argv
    DOCS.mkdir(exist_ok=True)
    INCOMING.mkdir(exist_ok=True)
    redactions = json.loads(REDACTIONS.read_text()) if REDACTIONS.exists() else []

    files = sorted(INCOMING.glob("*.md"))
    if not files:
        print("No files in incoming/. Export each doc as Markdown and save it there.")
        return 1

    done, problems = set(), 0
    for f in files:
        text = f.read_text(encoding="utf-8")
        rec = match_doc(first_heading(text))
        if rec is None:
            print(f"SKIP  {f.name}: first heading {first_heading(text)!r} matches no registry title")
            problems += 1
            continue
        slug, name, title = rec
        unmapped = []
        out = repoint(text, unmapped)
        for r in redactions:
            if r.get("file") == name and r["find"] in out:
                n = out.count(r["find"])
                out = out.replace(r["find"], r["replace"])
                print(f"REDACT {name}: {n} hit(s) for {r['find'][:40]!r}")
        header = (f"<!-- Source: https://claude.ai/artifact/{slug} | exported {date.today()} | "
                  f"links to sibling docs point at local files -->\n\n")
        out = header + "\n".join(l.rstrip() for l in out.splitlines()).strip() + "\n"
        (DOCS / name).write_text(out, encoding="utf-8")
        done.add(slug)
        links = len(LINK.findall(text)) - len(unmapped)
        print(f"OK    {f.name} -> docs/{name} ({links} cloud link(s) repointed)")
        for u in unmapped:
            print(f"  UNMAPPED link: {u}")
            problems += 1
        for i, line in enumerate(out.splitlines(), 1):
            for pat in SENSITIVE_HINTS:
                if re.search(pat, line, re.I):
                    print(f"  REVIEW {name}:{i}: matches /{pat}/")

    missing = [r[1] for r in REGISTRY if r[0] not in done]
    if missing:
        print("Not yet exported: " + ", ".join(missing))
    return 1 if strict and (problems or missing) else 0


if __name__ == "__main__":
    sys.exit(main())
