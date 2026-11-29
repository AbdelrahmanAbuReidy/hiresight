"""Build the public Hiresight repository from this private one, then check it.

The private repository holds raw Adzuna ads, labels with ad text and salaries, which must
never be published. Instead of copying the repository and deleting what is private (one
forgotten file leaks), this script copies only an allow-list of paths into a separate
folder, adds the public README and .gitignore, and then scans the result. It refuses to
finish if any check fails.

    .venv/Scripts/python tools/make_public.py ../hiresight-public

Run again after changes: the target folder's files are replaced, its .git folder is kept.
"""
import fnmatch
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_FILES = ROOT / "tools" / "public"      # README and .gitignore written for the public repo

# Paths that may be published (fnmatch patterns against git's tracked file list).
ALLOW = [
    "requirements.txt", "requirements-dev.txt",
    ".github/workflows/collect.yml",
    "collector/*.py",
    "transform/dbt_project.yml", "transform/profiles.yml",
    "transform/models/*", "transform/tests/*", "transform/seeds/*",
    "transform/macros/*", "transform/analyses/*",
    "pipeline/*.py", "pipeline/models/*",
    "analysis/*.py", "analysis/llm_prompt.md",
    "labelling/*.py", "labelling/labelling_guide.md",
    "research/adzuna_probe.py", "research/term_volumes_*.json",
    "dashboard/*",
    "site/*",
    "tools/screenshots.py", "tools/trace_logo.py", "tools/make_public.py",
    "data/runs.csv", "data/external/downloads.csv",
    "docs/*.md", "docs/brand/*", "docs/screenshots/*",
]
# Never published, even if an allow pattern matches.
DENY = [
    "docs/planning/*",              # job-search planning notes, not project material
    "docs/FINAL_README_TEMPLATE.md",  # replaced by the real README
    "docs/IN_ONE_PARAGRAPH.md",     # personal interview practice
    "data/raw/*", "data/predictions/*", "data/product/*",
    "labelling/*.csv", "labelling/*.json", "labelling/*_answers*.md",
    "research/adzuna_sample/*",
    "CLAUDE.md", "practice/*",
    "*.duckdb", "*.pbix", "*.pbit", "*/.pbi/*", "*.env", ".mcp.json",
]
# Words that must not appear in public text (case-insensitive), one per line. Kept in a
# private file because the list itself names things that must stay private.
FORBIDDEN_FILE = ROOT / "tools" / "public_forbidden_words.txt"
FORBIDDEN_WORDS = [w.strip().lower() for w in FORBIDDEN_FILE.read_text(encoding="utf8").splitlines()
                   if w.strip() and not w.startswith("#")] if FORBIDDEN_FILE.exists() else []


def tracked_files():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True)
    return out.stdout.splitlines()


def is_public(path):
    if any(fnmatch.fnmatch(path, p) for p in DENY):
        return False
    return any(fnmatch.fnmatch(path, p) for p in ALLOW)


def secret_values():
    """The real secret values on this laptop, so the scan looks for them, not only for shapes."""
    values = {}
    for name in [".adzuna.env", ".cloudflare.env"]:
        f = ROOT / name
        if not f.exists():
            continue
        for line in f.read_text(encoding="utf8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                key, value = line.split("=", 1)
                value = value.strip().strip("\"'")
                if len(value) >= 8:
                    values[f"{name}:{key.strip()}"] = value
    mcp = ROOT / ".mcp.json"
    if mcp.exists():
        for m in re.findall(r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})", mcp.read_text()):
            values[".mcp.json:github"] = m
    return values


def description_windows():
    """50-character pieces of every ad description, taken every 25 characters. Any passage of
    75 characters or more copied from an ad must contain one of them."""
    import duckdb
    db = ROOT / "transform" / "warehouse.duckdb"
    con = duckdb.connect(str(db), read_only=True)
    texts = [r[0] for r in con.execute(
        "select distinct description from fact_job_ad where description is not null").fetchall()]
    windows = set()
    for t in texts:
        t = " ".join(t.split())
        for i in range(0, max(len(t) - 50, 0) + 1, 25):
            windows.add(t[i:i + 50])
    return windows, len(texts)


SHAPES = re.compile(
    r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{32,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY")


def check(target):
    if not FORBIDDEN_WORDS:
        sys.exit(f"missing {FORBIDDEN_FILE.name}: the forbidden-word check cannot run")
    text_files = [p for p in target.rglob("*")
                  if p.is_file() and ".git" not in p.parts
                  and p.suffix.lower() not in {".png", ".jpg", ".joblib", ".ico", ".parquet"}]
    secrets = secret_values()
    windows, n_desc = description_windows()
    problems = []
    dash_files = []
    for p in text_files:
        rel = p.relative_to(target).as_posix()
        t = p.read_text(encoding="utf8", errors="ignore")
        low = t.lower()
        for name, value in secrets.items():
            if value in t:
                problems.append(f"{rel}: contains the value of {name}")
        if SHAPES.search(t):
            problems.append(f"{rel}: contains something shaped like a key")
        for w in FORBIDDEN_WORDS:
            if w in low:
                problems.append(f"{rel}: contains '{w}'")
        flat = " ".join(t.split())
        for i in range(0, max(len(flat) - 50, 0) + 1):
            if flat[i:i + 50] in windows:
                problems.append(f"{rel}: contains ad description text: '{flat[i:i + 50]}'")
                break
        if "\u2014" in t or "\u2013" in t:
            dash_files.append(f"{rel} ({t.count(chr(0x2014)) + t.count(chr(0x2013))})")
    if dash_files:
        problems.append("em or en dashes in: " + ", ".join(dash_files))
    print(f"checked {len(text_files)} text files against {len(secrets)} secret values, "
          f"{n_desc:,} ad descriptions, {len(FORBIDDEN_WORDS)} forbidden words and dashes")
    return problems


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    target = Path(sys.argv[1]).resolve()
    if target == ROOT or ROOT in target.parents:
        sys.exit("target must be outside the private repository")
    target.mkdir(parents=True, exist_ok=True)
    for child in target.iterdir():           # replace everything except the public repo's history
        if child.name != ".git":
            shutil.rmtree(child) if child.is_dir() else child.unlink()

    files = [f for f in tracked_files() if is_public(f)]
    for f in files:
        dest = target / f
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / f, dest)
    for f in PUBLIC_FILES.rglob("*"):
        if f.is_file():
            dest = target / f.relative_to(PUBLIC_FILES)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)
    print(f"copied {len(files)} of {len(tracked_files())} tracked files, plus the public README files")

    problems = check(target)
    if problems:
        print("\nNOT READY. Fix these first:")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    print("all checks passed")


if __name__ == "__main__":
    main()
