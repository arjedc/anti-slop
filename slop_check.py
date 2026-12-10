#!/usr/bin/env python3
"""Flag AI-looking text in files or a unified diff. Heuristic, read each hit."""
import argparse, json, os, re, sys

W, N = "warn", "note"

WORDS = (r"delve[sd]?|delving|tapestry|testament to|seamless(ly)?|leverag(es|ing) (the|our|your|this|its|ai)|leverage (our|your|their) |utiliz(e|es|ed|ing)|"
         r"elevate[sd]?|empower(s|ed|ing)?|unlock(s|ing)? (the|your)|harness(es|ing)? the|streamlin(e|es|ed|ing)|"
         r"cutting[- ]edge|game[- ]changer|in the realm of|ever[- ]evolving|embark(s|ed|ing)?|"
         r"meticulous(ly)?|in today's (fast-paced|digital)|revolutioni[sz]e|supercharge|unleash")
SOFT = r"robust|comprehensive|crucial|pivotal|vibrant|intricate|furthermore|moreover|landscape|navigat(e|ing) the"

RULES = [
    # (severity, kind, regex, message, applies_to) kind: any | prose | comment | string
    (W, "prose", WORDS, "filler word"),
    (N, "prose", SOFT, "overused word, check it's literal"),
    (W, "any", r"\b(great question|certainly!|absolutely!|i hope this helps|happy coding|let me know if you have any|i'?d be happy to|as an ai\b|feel free to reach out)", "sycophantic opener/closer"),
    (W, "prose", r"\b(dive|diving) (deep )?into\b|\blet'?s (dive|explore|unpack)\b|whether you'?re a\b.{0,40}\bor\b", "chatbot framing"),
    (N, "prose", r"\b\w+, \w+,? and \w+ (experience|performance|solution|platform)s?\b", "rule-of-three padding"),
    (W, "prose", r"it'?s (worth noting|important to note)|generally speaking|may potentially|could potentially", "hedging"),
    (W, "prose", r"\bnot (just|only|merely) (a|an|about)\b.{0,40}\b(it'?s|but)\b", "'not just X, it's Y'"),
    (N, "prose", r"^\s*(in conclusion|in summary|overall,|to sum up)", "summary ending"),
    (W, "prose", r"^\s*([-*]|#+)\s*[\U0001F300-\U0001FAFF☀-➿]", "emoji bullet/header"),
    (W, "comment", r"(=|-|\*|#){5,}.*\w.*(=|-|\*|#){3,}", "section banner comment"),
    (W, "comment", r"\bstep \d+\s*[:.-]", "step narration comment"),
    (W, "comment", r"\b(TODO: implement|add more .* as needed|\.\.\. ?rest of (the )?code|your[-_ ]api[-_ ]key)", "placeholder"),
    (N, "comment", r"^(initialize|loop (through|over)|return (the|a)|increment|set the|get the|create (a|the) new|call the|import )", "comment restates code"),
    (W, "string", r"[✅\U0001F680✨\U0001F389\U0001F525❌]", "emoji in log/string"),
    (N, "string", r"successfully!", "chirpy log message"),
    (W, "any", r"from-(purple|violet|indigo|fuchsia)-\d+.*to-(pink|purple|blue|indigo)-\d+|#667eea|#764ba2", "default purple gradient"),
    (N, "any", r"bg-clip-text\s+text-transparent|text-transparent\s+bg-clip-text", "gradient text headline"),
    (W, "any", r"lorem ipsum|\bjohn doe\b|feature [123]\b|acme (inc|corp)", "placeholder content"),
    (W, "any", r"revolutioni[sz]e your|all-in-one (solution|platform)|unlock the power", "stock hero copy"),
    (N, "code", r"\b(interface|class)\s+I?\w+(Factory|Impl|Helper)\b", "possible needless abstraction"),
    (N, "code", r"\b(function|def|const|let|var)\s+(handleData|processData|doStuff|data2|temp\d*|myFunction)\b", "generic name"),
]
COMPILED = [(s, k, re.compile(p, re.I), m) for s, k, p, m in RULES]
# fake companies and factories are the point of test/seed data
TEST_PATH = re.compile(r"(^|[\\/])(tests?|fixtures?|seeds?|__tests__|spec)([\\/]|$)|(^|[\\/])(test_|seed)\w*\.|\.(test|spec)\.\w+$|factories\.py$", re.I)
TEST_SKIP = {"placeholder content", "possible needless abstraction"}

CODE_EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".lua", ".luau", ".go", ".rs", ".c", ".cpp", ".cs", ".kt", ".swift", ".rb", ".php", ".css", ".html", ".vue", ".svelte"}
COMMENT = re.compile(r"(?://|#|--|/\*|^\s*\*)\s?(.*)")
STRING = re.compile(r"""(["'`])((?:\\.|(?!\1).)*)\1""")


def classify(path, line):
    """Return {kind: text} slices of the line to test."""
    ext = "." + path.rsplit(".", 1)[-1].lower() if "." in path else ""
    if ext not in CODE_EXT:
        return {"prose": line, "any": line, "comment": "", "string": "", "code": ""}
    parts = {"any": line, "code": line, "prose": "", "comment": "", "string": ""}
    stripped = STRING.sub('""', line)
    m = COMMENT.search(stripped)
    if m and not stripped[:m.start()].rstrip().endswith(":"):  # skip http:// etc
        c = line[m.start():].lstrip("/#-* ").strip()
        parts["comment"] = c
        parts["prose"] = c
    parts["string"] = " ".join(s[1] for s in STRING.findall(line))
    if ext in {".html", ".vue", ".svelte", ".jsx", ".tsx"}:
        parts["prose"] += " " + re.sub(r"<[^>]*>", " ", line)
    return parts


def scan_lines(path, lines):
    hits, dash_para, comments, code = [], 0, 0, 0
    for no, line in lines:
        if "slop-ignore" in line:  # opt out per line
            continue
        if not line.strip() or re.match(r"\s*([-*+]|\d+\.)\s", line):  # each list item is its own paragraph
            dash_para = 0
            if not line.strip():
                continue
        parts = classify(path, line)
        if parts["code"]:
            if parts["comment"] and line.lstrip()[:2] in ("//", "# ", "--", "/*", "* "):
                comments += 1
            else:
                code += 1
        for sev, kind, rx, msg in COMPILED:
            if msg in TEST_SKIP and TEST_PATH.search(path):
                continue
            text = parts.get(kind, "")
            m = text and rx.search(text)
            if m:
                hits.append((path, no, sev, msg, m.group(0).strip()))
        dashes = parts["prose"].count("—")
        dash_para += dashes
        if dashes and dash_para > 1:
            hits.append((path, no, W, "em dash overuse (>1 per paragraph)", "—"))
    if code >= 20 and comments / (comments + code) > 0.35:  # whole-file over-commenting
        hits.append((path, 0, N, f"over-commented ({comments} comment lines vs {code} code)", ""))
    return hits


def from_diff(text):
    files, cur, no = {}, None, 0
    for line in text.splitlines():
        if line.startswith("+++ "):
            cur = line[4:].split("\t")[0].removeprefix("b/")  # plain diff -u appends a timestamp
            files.setdefault(cur, [])
        elif line.startswith("@@"):
            no = int(re.search(r"\+(\d+)", line).group(1))
        elif cur and line.startswith("+"):
            files[cur].append((no, line[1:])); no += 1
        elif cur and not line.startswith("-"):
            no += 1
    return files


SKIP_DIRS = {".git", "node_modules", "__pycache__", "dist", "build", ".venv", "venv"}
TEXT_EXT = {".md", ".txt", ".py", ".js", ".jsx", ".ts", ".tsx", ".html", ".css", ".java", ".go", ".rs", ".c", ".cpp", ".cs", ".rb", ".php", ".lua", ".luau", ".kt", ".swift", ".vue", ".svelte"}


def expand(paths):
    for p in paths:
        if p != "-" and os.path.isdir(p):
            for root, dirs, names in os.walk(p):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for n in sorted(names):
                    if os.path.splitext(n)[1].lower() in TEXT_EXT:
                        yield os.path.join(root, n)
        else:
            yield p


def main():
    ap = argparse.ArgumentParser(prog="anti-slop", description="Flag AI tells in code, UI copy and prose.")
    ap.add_argument("paths", nargs="+", help="files, folders, or - for a diff on stdin")
    ap.add_argument("--min", choices=[N, W], default=N)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # windows console is cp1252
    hits = []
    for p in expand(a.paths):
        if p == "-":
            for f, ls in from_diff(sys.stdin.read()).items():
                hits += scan_lines(f, ls)
        else:
            with open(p, encoding="utf-8", errors="replace") as fh:
                hits += scan_lines(p, list(enumerate(fh.read().splitlines(), 1)))
    if a.min == W:
        hits = [h for h in hits if h[2] == W]
    if a.json:
        print(json.dumps([dict(zip(("file", "line", "severity", "rule", "match"), h)) for h in hits], indent=1, ensure_ascii=False))
    else:
        for f, no, sev, msg, m in hits:
            print(f"{f}:{no}: {sev}: {msg}: {m[:60]!r}")
        w = sum(h[2] == W for h in hits)
        print(f"{len(hits)} hits ({w} warn, {len(hits) - w} note)")
    sys.exit(1 if any(h[2] == W for h in hits) else 0)


if __name__ == "__main__":
    main()
