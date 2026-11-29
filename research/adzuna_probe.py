"""Probe Adzuna Singapore: description depth, agency share, buying-signal volume."""
import json, re, time, urllib.parse, urllib.request, pathlib, collections

ENV = pathlib.Path(__file__).resolve().parents[1] / ".adzuna.env"  # buyer-radar/.adzuna.env
OUT = pathlib.Path(__file__).parent / "adzuna_sample"
OUT.mkdir(exist_ok=True)
creds = dict(re.findall(r"^(ADZUNA_APP_\w+)=(.*)$", ENV.read_text(), re.M))
APP_ID, APP_KEY = creds["ADZUNA_APP_ID"].strip(), creds["ADZUNA_APP_KEY"].strip()
BASE = "https://api.adzuna.com/v1/api/jobs/sg/search/{page}"
calls = 0


def get(page=1, **params):
    global calls
    q = {"app_id": APP_ID, "app_key": APP_KEY, "results_per_page": 50, "content-type": "application/json", **params}
    url = BASE.format(page=page) + "?" + urllib.parse.urlencode(q)
    calls += 1
    try:
        with urllib.request.urlopen(url, timeout=40) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")[:300].replace(APP_KEY, "***").replace(APP_ID, "***")
        raise SystemExit(f"HTTP {e.code}: {body}")
    finally:
        time.sleep(3)  # stay well under 25/min


# 1. Representative sample: newest 200 ads in Singapore
general = []
for p in range(1, 5):
    d = get(page=p, sort_by="date")
    general += d.get("results", [])
    if p == 1:
        total_sg = d.get("count")
(OUT / "general.json").write_text(json.dumps(general, indent=1))

# 2. Buying-signal queries: 30-day counts plus one page each
signals = {
    "ERP": "ERP",
    "CRM": "CRM",
    "Salesforce": "Salesforce",
    "SAP": "SAP",
    "system implementation": "implementation",
    "digital transformation": "digital transformation",
}
sig = {}
for label, what in signals.items():
    d = get(page=1, what=what, max_days_old=30)
    sig[label] = {"count_30d": d.get("count"), "results": d.get("results", [])}
(OUT / "signals.json").write_text(json.dumps(sig, indent=1))

# ---------- analysis ----------
AGENCY_NAME = re.compile(
    r"recruit|staffing|personnel|manpower|resourc|talent|search|headhunt|consult|"
    r"michael page|page personnel|robert walters|robert half|hays|randstad|adecco|persolkelly|kelly services|"
    r"morgan mckinley|charterhouse|kerry consulting|gmp|links international|ambition|hudson|gravitas|"
    r"hrnet|trust recruit|scientec|jac recruitment|pasona|achieve|talentvis|stafflink|good job creations|"
    r"people profilers|capita|nikkei|search personnel|recruit express|recruitfirst|triton|samsung c&t",
    re.I,
)
AGENCY_TEXT = re.compile(r"\bEA\s*(licen[cs]e|lic|reg|registration|no)\b|\bR\d{6,8}\b|our client|on behalf of", re.I)


def is_agency(j):
    name = (j.get("company") or {}).get("display_name") or ""
    return bool(AGENCY_NAME.search(name) or AGENCY_TEXT.search(j.get("description") or ""))


def summarise(jobs, label):
    n = len(jobs)
    lens = sorted(len(j.get("description") or "") for j in jobs)
    names = [((j.get("company") or {}).get("display_name") or "(none)") for j in jobs]
    agency = sum(is_agency(j) for j in jobs)
    truncated = sum((j.get("description") or "").rstrip().endswith(("…", "...")) for j in jobs)
    print(f"\n=== {label}: {n} ads ===")
    if not n:
        return
    print(f"description length  min {lens[0]}  median {lens[n//2]}  max {lens[-1]} chars")
    print(f"descriptions ending in '...' (truncated): {truncated}/{n}")
    print(f"flagged as recruitment agency: {agency}/{n} = {agency/n:.0%}")
    print(f"distinct companies: {len(set(names))}")
    print("top companies:", collections.Counter(names).most_common(8))


print(f"Singapore total live ads on Adzuna: {total_sg:,}")
summarise(general, "Newest 200 ads")
print("\n=== Buying-signal volume, last 30 days ===")
for label, v in sig.items():
    ag = sum(is_agency(j) for j in v["results"])
    nres = len(v["results"]) or 1
    print(f"  {label:24s} {v['count_30d']:>6,} ads   (agency share in sample {ag/nres:.0%})")

allsig = [j for v in sig.values() for j in v["results"]]
summarise(allsig, "All signal samples combined")

print("\n=== 3 raw examples (as the classifier would see them) ===")
for j in sig["ERP"]["results"][:3]:
    print("-", j.get("title"), "|", (j.get("company") or {}).get("display_name"), "|", j.get("created", "")[:10])
    print("  ", (j.get("description") or "")[:500])
print("\nfields available per ad:", sorted(general[0].keys()) if general else [])
print(f"\nAPI calls used: {calls}")
