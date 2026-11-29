"""Rung 3: label job ads with an AI model on Cloudflare Workers AI, following the labelling guide.

Design and prompt frozen in docs/MODELLING_PLAN.md and analysis/llm_prompt.md before scoring.

Safety built in:
  - every answer is cached by ad, set-up and prompt version, so no ad is ever sent twice
  - a budget guard stops before the day's usage (UTC) passes 9,500 of the 10,000 free neurons
  - reads the training labels; the sealed test set needs --final (M5), and only for set-up A
  - the API token is read from .cloudflare.env and never printed

Usage:
  python analysis/llm_classifier.py --setup A          # label the training ads with set-up A
  python analysis/llm_classifier.py --score            # score every set-up cached so far
  python analysis/llm_classifier.py --setup A --final  # M5 only: label the sealed test ads
"""

import argparse
import datetime as dt
import json
import math
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "analysis" / "output" / "llm_cache.jsonl"              # experiments (git-ignored)
DAILY_FILE = ROOT / "data" / "predictions" / "ai_setup_a_v1.jsonl"    # daily pipeline (committed)
PROMPT_FILE = ROOT / "analysis" / "llm_prompt.md"
PROMPT_VERSION = 1
DAILY_BUDGET = 9000                     # neurons; Cloudflare gives 10,000 free a day, reset at 00:00 UTC

SETUPS = {
    "A": dict(model="@cf/qwen/qwen3-30b-a3b-fp8", thinking=False),
    "B": dict(model="@cf/google/gemma-4-26b-a4b-it", thinking=False),
    "C": dict(model="@cf/qwen/qwen3-30b-a3b-fp8", thinking=True),
    "D": dict(model="@cf/google/gemma-4-26b-a4b-it", thinking=True),
}


def credentials():
    """From the environment (GitHub Actions secrets) or the git-ignored .cloudflare.env.
    Returns (None, None) when neither has them."""
    values = {k: os.environ.get(k) for k in ("CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN")}
    env_file = ROOT / ".cloudflare.env"
    if not all(values.values()) and env_file.exists():
        for line in open(env_file, encoding="utf-8"):
            m = re.match(r"^\s*(CLOUDFLARE_[A-Z_]+)\s*=\s*(.*?)\s*$", line)
            if m:
                values[m.group(1)] = m.group(2)
    return values.get("CLOUDFLARE_ACCOUNT_ID") or None, values.get("CLOUDFLARE_API_TOKEN") or None


def system_prompt():
    return PROMPT_FILE.read_text(encoding="utf-8").split("\n---\n", 1)[1].strip()


def read_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def read_cache():
    return read_jsonl(CACHE)


def cloudflare_neurons_today(account, token):
    """Today's neurons (UTC) as Cloudflare counts them, for everything on the account. None if
    the token may not read it: that needs the Account Analytics: Read permission."""
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    query = """query($account: string!, $date: Date!) { viewer { accounts(filter: {accountTag: $account}) {
        aiInferenceAdaptiveGroups(filter: {date_geq: $date, date_leq: $date}, limit: 100) {
            sum { totalNeurons } } } } }"""
    request = urllib.request.Request(
        "https://api.cloudflare.com/client/v4/graphql",
        data=json.dumps({"query": query, "variables": {"account": account, "date": today}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            groups = json.load(response)["data"]["viewer"]["accounts"][0]["aiInferenceAdaptiveGroups"]
        return sum(g["sum"]["totalNeurons"] or 0 for g in groups)
    except Exception:
        return None


def neurons_used_today(account=None, token=None):
    """The day's usage (UTC), never undercounted: the larger of Cloudflare's own figure (when the
    token may read it) and the answers recorded here, in the experiment cache and the daily
    file, each counted once. Counting only one file let a run overspend on 22 Oct 2026."""
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    recorded = {(r["ad_id"], r["setup"], r["at"]): r.get("neurons") or 0
                for path in (CACHE, DAILY_FILE) for r in read_jsonl(path) if r["at"].startswith(today)}
    reported = cloudflare_neurons_today(account, token) if token else None
    return max(sum(recorded.values()), reported or 0)


def call(account, token, setup, ad):
    """One request. Returns (label, reason, neurons, valid_json)."""
    user = f"Company: {ad['company']}\nTitle: {ad['title']}\nDescription: {ad['description']}"
    payload = {"temperature": 0, "max_tokens": 2000 if setup["thinking"] else 120,
               "messages": [{"role": "system", "content": system_prompt()},
                            {"role": "user", "content": user if setup["thinking"] or "qwen" not in setup["model"]
                             else "/no_think " + user}]}
    if "gemma" in setup["model"] and not setup["thinking"]:
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    request = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{setup['model']}",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "buyer-radar/0.1"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                result = json.load(response)["result"]
            break
        except urllib.error.HTTPError as error:
            if error.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(15 * (attempt + 1))
                continue
            raise RuntimeError(f"HTTP {error.code}: {error.read().decode()[:200].replace(token, '***')}")
    content = (result["choices"][0]["message"].get("content") or "").strip()
    neurons = (result.get("usage") or {}).get("neurons")
    match = re.search(r"\{.*\}", content, flags=re.S)
    try:
        answer = json.loads(match.group(0)) if match else {}
        label = str(answer.get("label", "")).upper()
        if label in ("BUYER", "NOT_BUYER", "UNSURE"):
            return label, str(answer.get("reason", ""))[:200], neurons, True
    except json.JSONDecodeError:
        pass
    return None, content[:200], neurons, False


def labelled_ads(label_set="training"):
    """The labelled ads. The sealed test set ('test') is passed only with --final, in M5."""
    con = duckdb.connect(str(ROOT / "transform" / "warehouse.duckdb"), read_only=True)
    rows = con.sql("""
        select l.ad_id, l.is_buyer, l.sampling_weight, c.company_name as company, f.title, f.description
        from fact_label l
        join fact_job_ad f using (ad_id)
        join dim_company c on c.company_key = f.company_key
        where l.is_official and l.label_set = $label_set
        order by l.ad_id""", params={"label_set": label_set}).fetchall()
    con.close()
    return [dict(zip(["ad_id", "is_buyer", "weight", "company", "title", "description"], r)) for r in rows]


def classify(account, token, name, ad):
    """One ad, one record: retries an invalid reply once, then records UNSURE. Also used by
    pipeline/predict.py, so the daily pipeline runs exactly the classifier scored in M5."""
    setup = SETUPS[name]
    label, reason, neurons, valid = call(account, token, setup, ad)
    if not valid:
        label, reason, neurons2, valid = call(account, token, setup, ad)
        neurons = (neurons or 0) + (neurons2 or 0)
        label = label if valid else "UNSURE"
    return {"ad_id": ad["ad_id"], "setup": name, "prompt_version": PROMPT_VERSION,
            "model": setup["model"], "thinking": setup["thinking"], "label": label,
            "reason": reason, "valid_json": valid, "neurons": neurons,
            "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}


def label_setup(name, label_set):
    account, token = credentials()
    if not token:
        raise SystemExit("no Cloudflare credentials in the environment or .cloudflare.env")
    setup = SETUPS[name]
    cache = read_cache()
    done = {(r["ad_id"], r["setup"], r["prompt_version"]) for r in cache}
    todo = [ad for ad in labelled_ads(label_set) if (ad["ad_id"], name, PROMPT_VERSION) not in done]
    used = neurons_used_today(account, token)
    print(f"set-up {name} ({setup['model']}, thinking {'on' if setup['thinking'] else 'off'}): "
          f"{len(todo)} ads to label; {used:.0f} neurons used today")
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    with open(CACHE, "a", encoding="utf-8") as out:
        for i, ad in enumerate(todo, start=1):
            if used >= DAILY_BUDGET:
                print(f"budget guard: stopping at {used:.0f} neurons today; rerun tomorrow to continue")
                return
            record = classify(account, token, name, ad)
            used += record["neurons"] or 0
            out.write(json.dumps(record) + "\n")
            out.flush()
            if i % 25 == 0:
                print(f"  {i} of {len(todo)} done, {used:.0f} neurons used today")
    print(f"set-up {name} complete; {used:.0f} neurons used today")


def wilson(k, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half


def score(label_set):
    ads = {ad["ad_id"]: ad for ad in labelled_ads(label_set)}
    cache = [r for r in read_cache() if r["prompt_version"] == PROMPT_VERSION and r["ad_id"] in ads]
    buyers = sum(ad["is_buyer"] for ad in ads.values())
    print(f"{label_set} labels: {len(ads)} ads, {buyers} buyers; prompt version {PROMPT_VERSION}\n")
    print("| Set-up | Labelled | Flagged | Buyers caught | Precision (95% range) | Recall | F1 | "
          "Precision weighted | Invalid replies | Neurons per ad |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for name, setup in SETUPS.items():
        rows = [r for r in cache if r["setup"] == name]
        if not rows:
            continue
        flagged = [r for r in rows if r["label"] == "BUYER"]
        hits = [r for r in flagged if ads[r["ad_id"]]["is_buyer"]]
        caught_of = sum(ads[r["ad_id"]]["is_buyer"] for r in rows)
        precision = len(hits) / len(flagged) if flagged else 0.0
        recall = len(hits) / caught_of if caught_of else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        w_flag = sum(ads[r["ad_id"]]["weight"] for r in flagged)
        w_prec = sum(ads[r["ad_id"]]["weight"] for r in hits) / w_flag if w_flag else 0.0
        lo, hi = wilson(len(hits), len(flagged))
        per_ad = sum(r["neurons"] or 0 for r in rows) / len(rows)
        print(f"| {name}: {setup['model'].split('/')[-1]}, thinking {'on' if setup['thinking'] else 'off'} | "
              f"{len(rows)} | {len(flagged)} | {len(hits)} of {caught_of} | {precision:.1%} ({lo:.0%} to {hi:.0%}) | "
              f"{recall:.1%} | {f1:.2f} | {w_prec:.1%} | {sum(not r['valid_json'] for r in rows)} | {per_ad:.1f} |")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--setup", choices=sorted(SETUPS))
    parser.add_argument("--score", action="store_true")
    parser.add_argument("--final", action="store_true", help="M5 only: use the sealed test set")
    args = parser.parse_args()
    label_set = "test" if args.final else "training"
    if args.final and args.setup and args.setup != "A":
        parser.error("only the chosen set-up, A, is run on the sealed test set")
    if args.setup:
        label_setup(args.setup, label_set)
    if args.score:
        score(label_set)


if __name__ == "__main__":
    main()
