#!/opt/homebrew/bin/python3
"""dsa: one log, one file per problem, one commit, across GFG / LeetCode / AtCoder.

Commands
  dsa gfg "<title>" -t <topic> [-u <gfg url>]   start a GFG course problem (suggests a LeetCode match)
  dsa lc <number|slug|url> [-t <topic>]          start a LeetCode problem (reuses the GFG file if linked)
  dsa ac <contest> [-n 7]                        start an AtCoder contest folder (abc385 -> a.py .. g.py)
  dsa done [query]                               check insight, log, commit, push (default: current problem)
  dsa review                                     list problems due for revision
  dsa reviewed <query>                           mark a revision done, schedule the next one
  dsa relink <query>                             choose the LeetCode match again
  dsa open [query]                               open a problem's file
  dsa status                                     counts and current problem
  dsa lc-sync                                    download LeetCode's public problem list for matching
"""
import argparse
import csv
import datetime as dt
import difflib
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("DSA_HOME", Path.home() / "Desktop/Personal/Data-Structures-and-Algorithms"))
LOG = ROOT / "dsa_log.csv"
GFG_DIR = "Python/GFG_Course"
LC_DIR = "Python/Leetcode"
AC_DIR = "atcoder_contests"
LC_CACHE = ROOT / ".cache" / "lc_problems.json"
CURRENT = ROOT / ".cache" / "current"
REVIEW_GAPS = [3, 7, 30]  # days after solving, then after each revision
FIELDS = ["key", "platform", "topic", "title", "file", "gfg_url", "lc_id", "lc_slug",
          "lc_title", "status", "started", "solved", "stage", "next_review", "reviews"]
MARKER = "# ---- accepted solution below ----"


# ---------- helpers ----------
def today():
    return dt.date.today().isoformat()


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:80]


def die(msg):
    print(f"✗ {msg}")
    sys.exit(1)


def read_log():
    if not LOG.exists():
        return []
    with LOG.open() as f:
        return list(csv.DictReader(f))


def write_log(rows):
    with LOG.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})


def find_row(rows, query):
    """Find a row by key, lc slug/number, or fuzzy title."""
    if not query:
        if not CURRENT.exists():
            die("No current problem. Pass a name.")
        query = CURRENT.read_text().strip()
    q = query.strip().lower()
    for r in rows:
        if q in (r["key"].lower(), r["lc_slug"].lower(), r["lc_id"]):
            return r
    hits = [r for r in rows if q in r["title"].lower() or q in r["key"].lower()]
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        print("Several matches:")
        for i, r in enumerate(hits, 1):
            print(f"  {i}) [{r['platform']}] {r['title']}")
        return hits[int(ask("Pick: ")) - 1]
    die(f"No problem matching '{query}'.")


def ask(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def set_current(key):
    CURRENT.parent.mkdir(parents=True, exist_ok=True)
    CURRENT.write_text(key)


def open_file(path):
    if os.environ.get("DSA_NO_OPEN"):
        return
    editor = os.environ.get("DSA_EDITOR")
    cmd = [editor, str(path)] if editor else ["open", "-a", "Visual Studio Code", str(path)]
    try:
        subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        pass


def git(*args, check=True):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=check)


# ---------- LeetCode list ----------
def load_lc():
    if LC_CACHE.exists():
        return json.loads(LC_CACHE.read_text())
    return []


def save_lc(problems):
    LC_CACHE.parent.mkdir(parents=True, exist_ok=True)
    LC_CACHE.write_text(json.dumps(problems))


def remember_lc(p):
    """Add a manually entered problem to the cache so it can be matched later."""
    problems = load_lc()
    if not any(x["slug"] == p["slug"] for x in problems):
        problems.append(p)
        save_lc(problems)


def cmd_lc_sync(_):
    query = ("query q($skip:Int,$limit:Int){questionList(categorySlug:\"\",limit:$limit,skip:$skip,filters:{})"
             "{totalNum data{questionFrontendId title titleSlug difficulty isPaidOnly}}}")
    out, skip, limit = [], 0, 1000
    while True:
        body = json.dumps({"query": query, "variables": {"skip": skip, "limit": limit}}).encode()
        req = urllib.request.Request("https://leetcode.com/graphql", data=body, headers={
            "Content-Type": "application/json", "User-Agent": "Mozilla/5.0",
            "Referer": "https://leetcode.com/problemset/"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.load(resp)["data"]["questionList"]
        except Exception as e:  # noqa: BLE001
            die(f"Could not download the LeetCode list ({e}). Manual entry still works: type a number, slug or URL.")
        for q in data["data"]:
            out.append({"id": q["questionFrontendId"], "title": q["title"], "slug": q["titleSlug"],
                        "difficulty": q["difficulty"], "paid": q["isPaidOnly"]})
        skip += limit
        if skip >= data["totalNum"]:
            break
    merged = {p["slug"]: p for p in load_lc()}
    merged.update({p["slug"]: p for p in out})
    save_lc(list(merged.values()))
    print(f"✓ Cached {len(merged)} LeetCode problems.")


def norm_title(s):
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", s.lower()).split())


def suggest_lc(title, n=5):
    problems = load_lc()
    t = norm_title(title)
    tw = set(t.split())
    scored = []
    for p in problems:
        pt = norm_title(p["title"])
        pw = set(pt.split())
        jacc = len(tw & pw) / len(tw | pw) if tw | pw else 0
        score = 0.6 * difflib.SequenceMatcher(None, t, pt).ratio() + 0.4 * jacc
        scored.append((score, p))
    scored.sort(key=lambda x: -x[0])
    return [p for s, p in scored[:n] if s > 0.3]


def parse_lc_input(s):
    """Accept '684', 'redundant-connection' or a LeetCode URL."""
    s = s.strip()
    m = re.search(r"leetcode\.com/problems/([a-z0-9-]+)", s)
    if m:
        s = m.group(1)
    problems = load_lc()
    if s.isdigit():
        for p in problems:
            if p["id"] == s:
                return p
        slug = ask(f"Problem {s} isn't cached. Its slug (e.g. two-sum): ")
        if not slug:
            return None
        p = {"id": s, "title": slug.replace("-", " ").title(), "slug": slug, "difficulty": "", "paid": False}
        remember_lc(p)
        return p
    if re.fullmatch(r"[a-z0-9-]+", s):
        for p in problems:
            if p["slug"] == s:
                return p
        num = ask(f"'{s}' isn't cached. Its LeetCode number (Enter to skip): ")
        p = {"id": num, "title": s.replace("-", " ").title(), "slug": s, "difficulty": "", "paid": False}
        remember_lc(p)
        return p
    return None


def pick_lc(title):
    """Interactive LeetCode match picker. Returns a problem dict or None."""
    while True:
        cands = suggest_lc(title)
        if cands:
            print("Possible LeetCode matches:")
            for i, p in enumerate(cands, 1):
                diff = f"  ({p['difficulty']})" if p.get("difficulty") else ""
                print(f"  {i}) {p['id']}. {p['title']}{diff}")
        elif not load_lc():
            print("(No LeetCode list cached yet. Run `dsa lc-sync`, or type a number / slug / URL.)")
        else:
            print("No close title match.")
        choice = ask("Pick 1-5, type a LeetCode number/slug/URL, s=search other words, 0=none: ")
        if choice in ("", "0"):
            return None
        if choice.isdigit() and cands and 1 <= int(choice) <= len(cands) and len(choice) == 1:
            return cands[int(choice) - 1]
        if choice.lower() == "s":
            title = ask("Search words: ") or title
            continue
        p = parse_lc_input(choice)
        if p:
            return p
        print("Didn't understand that, try again.")


# ---------- file template ----------
def lc_url(slug):
    return f"https://leetcode.com/problems/{slug}/" if slug else ""


def template(title, topic, gfg_url, lc):
    lc_line = f"{lc['id']}. {lc['title']}  {lc_url(lc['slug'])}" if lc else "-"
    return f'''"""
Title:      {title}
Topic:      {topic}
GFG:        {gfg_url or "-"}
LeetCode:   {lc_line}

Pattern:
Insight:
Time:                Space:
"""

{MARKER}

'''


def update_header_lc(path, lc):
    text = path.read_text()
    lc_line = f"{lc['id']}. {lc['title']}  {lc_url(lc['slug'])}" if lc else "-"
    text = re.sub(r"^LeetCode:.*$", f"LeetCode:   {lc_line}", text, count=1, flags=re.M)
    path.write_text(text)


def missing_fields(path):
    text = path.read_text()
    missing = []
    for field in ("Pattern", "Insight"):
        m = re.search(rf"^{field}:[ \t]*(.*)$", text, flags=re.M)
        if not m or not m.group(1).strip():
            missing.append(field)
    code = text.split(MARKER, 1)[1].strip() if MARKER in text else ""
    if not code:
        missing.append("solution code")
    return missing


# ---------- commands ----------
def start_problem(rows, row, path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(content)
    rows.append(row)
    write_log(rows)
    set_current(row["key"])
    print(f"✓ Created {path.relative_to(ROOT)}")
    open_file(path)


def cmd_gfg(a):
    rows = read_log()
    topic = slugify(a.topic or ask("Topic (e.g. graph, dp, tree): ") or "misc")
    key = f"{GFG_DIR}/{topic}/{slugify(a.title)}"
    for r in rows:
        if r["key"] == key:
            print(f"Already logged ({r['status']}). Opening it.")
            set_current(key)
            open_file(ROOT / r["file"])
            return
    lc = pick_lc(a.title)
    if lc:
        for r in rows:
            if r["lc_slug"] == lc["slug"]:
                print(f"Note: LeetCode {lc['id']} is already linked to '{r['title']}'.")
    path = ROOT / (key + ".py")
    row = {"key": key, "platform": "gfg", "topic": topic, "title": a.title, "file": str(path.relative_to(ROOT)),
           "gfg_url": a.url or "", "lc_id": lc["id"] if lc else "", "lc_slug": lc["slug"] if lc else "",
           "lc_title": lc["title"] if lc else "", "status": "in-progress", "started": today(),
           "stage": "0", "reviews": "0"}
    start_problem(rows, row, path, template(a.title, topic, a.url, lc))
    if lc:
        print(f"  LeetCode to submit after GFG: {lc_url(lc['slug'])}")


def cmd_lc(a):
    rows = read_log()
    lc = parse_lc_input(a.problem)
    if not lc:
        die("Give a LeetCode number, slug or URL.")
    for r in rows:
        if r["lc_slug"] == lc["slug"]:
            where = "linked to GFG problem" if r["platform"] == "gfg" else "already logged"
            print(f"✓ {where}: {r['title']} ({r['status']}). Opening it.")
            set_current(r["key"])
            open_file(ROOT / r["file"])
            return
    topic = slugify(a.topic or ask("Topic (e.g. graph, dp, tree): ") or "misc")
    key = f"{LC_DIR}/{topic}/{lc['id'].zfill(4) + '_' if lc['id'] else ''}{slugify(lc['slug'])}"
    path = ROOT / (key + ".py")
    row = {"key": key, "platform": "leetcode", "topic": topic, "title": lc["title"],
           "file": str(path.relative_to(ROOT)), "lc_id": lc["id"], "lc_slug": lc["slug"],
           "lc_title": lc["title"], "status": "in-progress", "started": today(), "stage": "0", "reviews": "0"}
    start_problem(rows, row, path, template(lc["title"], topic, "", lc))


AC_TEMPLATE = '''import sys
input = sys.stdin.readline


def main():
    pass


main()
'''


def cmd_ac(a):
    rows = read_log()
    contest = a.contest.lower().replace("_", "")
    m = re.fullmatch(r"([a-z]+)(\d+)", contest)
    key = f"{AC_DIR}/{m.group(1)}_{m.group(2)}" if m else f"{AC_DIR}/{contest}"
    for r in rows:
        if r["key"] == key:
            print("Already logged. Opening it.")
            set_current(key)
            open_file(ROOT / key)
            return
    folder = ROOT / key
    folder.mkdir(parents=True, exist_ok=True)
    for letter in "abcdefg"[: a.n]:
        f = folder / f"{letter}.py"
        if not f.exists():
            f.write_text(AC_TEMPLATE)
    notes = folder / "notes.md"
    if not notes.exists():
        notes.write_text(f"# {contest.upper()}  ({today()})\n\nhttps://atcoder.jp/contests/{contest}\n\n"
                         "Solved in contest:\nUpsolved:\n\n## Insights\n- \n")
    rows.append({"key": key, "platform": "atcoder", "topic": "contest", "title": contest.upper(),
                 "file": key, "status": "in-progress", "started": today(), "stage": "0", "reviews": "0"})
    write_log(rows)
    set_current(key)
    print(f"✓ Created {key}/ (a.py .. {'abcdefg'[a.n - 1]}.py, notes.md)")
    open_file(folder)


def push():
    if not git("remote", check=False).stdout.strip():
        print("  (No GitHub remote set, so this was committed locally only.)")
        return
    r = git("push", check=False)
    print("✓ Pushed to GitHub." if r.returncode == 0 else "  Push failed (offline?). It will go with the next push.")


def commit(paths, message):
    git("add", *paths)
    if not git("diff", "--cached", "--quiet", "--", *paths, check=False).returncode:
        print("  Nothing new to commit.")
        return
    git("commit", "-m", message, "--", *paths)
    print(f"✓ Committed: {message}")
    push()


def cmd_done(a):
    rows = read_log()
    r = find_row(rows, a.query)
    path = ROOT / r["file"]
    if r["platform"] == "atcoder":
        changed = [f for f in sorted(path.glob("*.py")) if f.read_text() != AC_TEMPLATE]
        if not changed:
            die("No AtCoder solutions written yet.")
    else:
        missing = missing_fields(path)
        if missing and not a.force:
            die(f"Fill in: {', '.join(missing)} in {r['file']} (or use --force).")
    if r["status"] == "in-progress":
        r["status"] = "solved"
        r["solved"] = today()
        r["stage"] = "0"
        r["next_review"] = (dt.date.today() + dt.timedelta(days=REVIEW_GAPS[0])).isoformat()
    write_log(rows)
    if r["platform"] == "gfg":
        msg = f"gfg({r['topic']}): {r['title']}" + (f" [+lc {r['lc_id']}]" if r["lc_id"] else "")
    elif r["platform"] == "leetcode":
        msg = f"lc({r['topic']}): {r['lc_id']}. {r['title']}"
    else:
        msg = f"atcoder: {r['title']}"
    commit([r["file"], LOG.name], msg)
    if r["platform"] == "gfg" and r["lc_slug"]:
        print(f"  Reminder: submit on LeetCode too, {lc_url(r['lc_slug'])}")
    if r["next_review"]:
        print(f"  Next revision: {r['next_review']}")


def cmd_review(_):
    rows = read_log()
    due = sorted((r for r in rows if r["status"] == "solved" and r["next_review"] and r["next_review"] <= today()),
                 key=lambda r: r["next_review"])
    if not due:
        print("Nothing due today.")
        return
    print(f"{len(due)} due for revision (re-solve from scratch, then `dsa reviewed <name>`):")
    for r in due:
        link = lc_url(r["lc_slug"]) or r["gfg_url"] or r["file"]
        print(f"  [{r['topic']}] {r['title']}  (due {r['next_review']})  {link}")


def cmd_reviewed(a):
    rows = read_log()
    r = find_row(rows, a.query)
    stage = int(r["stage"] or 0) + 1
    r["stage"] = str(stage)
    r["reviews"] = str(int(r["reviews"] or 0) + 1)
    if stage < len(REVIEW_GAPS):
        r["next_review"] = (dt.date.today() + dt.timedelta(days=REVIEW_GAPS[stage])).isoformat()
        print(f"✓ {r['title']}: next revision {r['next_review']}")
    else:
        r["next_review"] = ""
        r["status"] = "mastered"
        print(f"✓ {r['title']}: mastered, no more revisions scheduled.")
    write_log(rows)
    commit([LOG.name], f"review: {r['title']}")


def cmd_relink(a):
    rows = read_log()
    r = find_row(rows, a.query)
    if r["platform"] != "gfg":
        die("Relink is for GFG problems.")
    lc = pick_lc(r["title"])
    r["lc_id"], r["lc_slug"], r["lc_title"] = (lc["id"], lc["slug"], lc["title"]) if lc else ("", "", "")
    write_log(rows)
    update_header_lc(ROOT / r["file"], lc)
    print(f"✓ Linked to {lc['id']}. {lc['title']}" if lc else "✓ Unlinked.")


def cmd_open(a):
    r = find_row(read_log(), a.query)
    set_current(r["key"])
    print(ROOT / r["file"])
    open_file(ROOT / r["file"])


def cmd_status(_):
    rows = read_log()
    by = {}
    for r in rows:
        by.setdefault(r["platform"], {}).setdefault(r["status"], 0)
        by[r["platform"]][r["status"]] += 1
    for plat, counts in sorted(by.items()):
        print(f"{plat:9} " + "  ".join(f"{k}: {v}" for k, v in sorted(counts.items())))
    due = sum(1 for r in rows if r["status"] == "solved" and r["next_review"] and r["next_review"] <= today())
    print(f"due for revision: {due}")
    print(f"LeetCode list cached: {len(load_lc())} problems")
    if CURRENT.exists():
        print(f"current: {CURRENT.read_text().strip()}")


def main():
    if not (ROOT / ".git").exists():
        die(f"{ROOT} isn't set up as a Git repository.")
    p = argparse.ArgumentParser(prog="dsa", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("gfg"); s.add_argument("title"); s.add_argument("-t", "--topic"); s.add_argument("-u", "--url")
    s.set_defaults(fn=cmd_gfg)
    s = sub.add_parser("lc"); s.add_argument("problem"); s.add_argument("-t", "--topic"); s.set_defaults(fn=cmd_lc)
    s = sub.add_parser("ac"); s.add_argument("contest"); s.add_argument("-n", type=int, default=7); s.set_defaults(fn=cmd_ac)
    s = sub.add_parser("done"); s.add_argument("query", nargs="?"); s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_done)
    sub.add_parser("review").set_defaults(fn=cmd_review)
    s = sub.add_parser("reviewed"); s.add_argument("query"); s.set_defaults(fn=cmd_reviewed)
    s = sub.add_parser("relink"); s.add_argument("query"); s.set_defaults(fn=cmd_relink)
    s = sub.add_parser("open"); s.add_argument("query", nargs="?"); s.set_defaults(fn=cmd_open)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    sub.add_parser("lc-sync").set_defaults(fn=cmd_lc_sync)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
