"""Dispatch numbered script drafts to the project's Codex translator role.

Run from the root with Python 3.11+, e.g. python -X utf8 tools/translate_queue.py
w30d:511-513 w30e:514-516. Keeps drafts and agent logs under work/, never merges.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tomllib

import batches

ROOT = Path("work/tl")
LOG = ROOT / "drafts"


def read(path):
    return Path(path).read_text(encoding="utf8")


def request(tag, prompt):
    # Only reuse complete responses for the exact same input and instructions.
    key = hashlib.sha256(prompt.encode("utf8")).hexdigest()[:16]
    output = LOG / f"{tag}_{key}.txt"
    if output.is_file() and output.stat().st_size:
        return read(output)
    exe = shutil.which("codex")
    if not exe:
        raise RuntimeError("Codex CLI not on PATH")
    cmd = [exe, "exec", "-s", "read-only", "--ephemeral",
           "-o", str(output), "-"]
    with (LOG / f"{tag}.log").open("wb") as log:
        subprocess.run(cmd, input=prompt.encode("utf8"), stdout=log,
                       stderr=subprocess.STDOUT, check=True, timeout=900)
    return read(output)


def context(rows):
    result = []
    ids = {row[0] for row in rows}
    for file in dict.fromkeys(row[0][2:].rsplit(":", 1)[0] for row in rows):
        result.append(file)
        script = json.loads(read(Path("script/script") / (file + ".json")))["entries"]
        ecg = Path("script/ecg") / (file + ".json")
        if ecg.is_file():
            script.extend(json.loads(read(ecg))["entries"])
            script.sort(key=lambda e: e["offset"])
        wanted = {n+j for n, e in enumerate(script) if e["id"] in ids for j in range(-3, 4)}
        for n, e in enumerate(script):
            if n in wanted:
                result.append(e["id"].rsplit(":", 1)[1] + " " + e["jp"] + " " + e["en"])
    return "\n".join(result)


def parse(answer, expected):
    result = {}
    for line in answer.splitlines():
        match = re.fullmatch(r"(\d+)\s*\|(.+)", line)
        if match:
            i = int(match[1])
            if i not in expected or i in result:
                raise ValueError(f"unexpected or duplicate index {i}")
            result[i] = match[2].rstrip()
    if result.keys() != set(expected):
        raise ValueError(f"missing {sorted(set(expected) - result.keys())}")
    return result


def translate(name, role, entries, terms):
    out = ROOT / f"{name}.out.tsv"
    if out.exists():
        if batches.check_batch(name, entries, terms)[0]:
            raise ValueError(f"Existing draft needs manual fixes: {name}")
        return
    rows = batches.read_tsv(ROOT / f"{name}.tsv")
    inputs = {i: f"{i}|{key}|{who}|{limit}|{jp}" for i, (key, who, box, limit, jp)
              in enumerate(rows, 1)}
    brief = role + "\n" + read(f"build/terms_{name}.txt") + """
Dispatch adaptation: all files supplied inline, read to the end, NO tools. The controller
writes TSVs and runs checks on your behalf. Use the numeric row key, one line per row
exactly NUMBER|English, in source order, no Markdown. Report NEW TERM or UNSURE after
all rows. For script_msg use {br} for natural phrasing, about 35 letters per line,
at most 3 lines. For sweet_ecg never use {br}, max 38 characters. These are Akuji's
inner thoughts. Use the adjacent Japanese in the context for their meaning.
Context only (offset JP EN, not for output):
""" + context(rows)
    draft = {}
    pending = inputs
    for attempt in range(4):
        tag = f"{name}_{attempt}"
        prompt = brief + "\nTranslate ONLY these rows. If a previous draft failed, correct it.\n"
        prompt += "\n".join(pending.values())
        answer = request(tag, prompt)
        draft.update(parse(answer, pending))
        pending = {}
        for i, row in enumerate(rows, 1):
            errors = batches.problems(entries[row[0]], draft[i], terms)
            if errors:
                pending[i] = f"{inputs[i]} | Previous: {draft[i]} | Errors: {errors}"
        if not pending:
            break
    with out.open("x", encoding="utf8", newline="\n") as stream:
        for i, row in enumerate(rows, 1):
            stream.write(f"{row[0]}\t{draft[i]}\n")
    subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "check", name], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groups", nargs="+")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("Select at least one worker")
    used, labels = set(), set()
    for spec in args.groups:
        match = re.fullmatch(r"([a-zA-Z0-9_-]+):(\d+)-(\d+)", spec)
        if not match:
            parser.error("Use label:first-last, e.g. w30d:511-513")
        label, start, end = match[1], int(match[2]), int(match[3])
        if start < 1 or start > end or end > 999:
            parser.error(f"Invalid batch range: {spec}")
        span = set(range(start, end + 1))
        if used & span or label in labels:
            parser.error(f"Overlapping batches or duplicate label: {spec}")
        used.update(span)
        labels.add(label)
    LOG.mkdir(parents=True, exist_ok=True)
    role = tomllib.loads(read(".codex/agents/translator.toml"))["developer_instructions"]
    for f in ("docs/translator-brief.md", "docs/style-reference.md", "docs/synopsis.md", "glossary.md"):
        role += "\n" + read(f)
    entries, terms = batches.index(), batches.glossary()

    def group(spec):
        label, span = spec.split(":")
        start, end = map(int, span.split("-"))
        names = [f"b{i:03d}" for i in range(start, end + 1)]
        try:
            for name in names:
                print(label, name, flush=True)
                translate(name, role, entries, terms)
            report = Path("work/review") / f"{label}_report.md"
            if report.exists():
                raise FileExistsError(report)
            subprocess.run([sys.executable, "-X", "utf8", "tools/review_batches.py", label,
                            *names], check=True)
            return True
        except Exception as exc:
            print(spec, str(exc), flush=True)
            return False

    with ThreadPoolExecutor(args.workers) as executor:
        if not all(list(executor.map(group, args.groups))):
            sys.exit(1)


if __name__ == "__main__":
    main()
