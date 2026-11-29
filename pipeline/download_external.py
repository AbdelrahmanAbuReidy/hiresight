"""Download the external datasets from data.gov.sg into data/external/.

Two sources, both under the Singapore Open Data Licence:
  ACRA  - the company register, "ACRA Information on Corporate Entities": 27 files (A to Z,
          and one for names starting with a number or symbol) with legal name, status, type,
          industry code (SSIC), number of officers and former names. ACRA-registered
          entities only: government ministries and statutory boards are not in it
  GeBIZ - government procurement awards

Files are saved gzipped and never edited, like the Adzuna raw files. Each download is logged
in data/external/downloads.csv, so every build knows which version of the data it used.
ACRA updates monthly and GeBIZ yearly, so this runs monthly, not daily.

Usage: python pipeline/download_external.py
"""

import csv
import datetime as dt
import gzip
import json
import re
import shutil
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "external"
MANIFEST = OUT_DIR / "downloads.csv"

META_URL = "https://api-production.data.gov.sg/v2/public/api/datasets/{id}/metadata"
COLLECTION_URL = "https://api-production.data.gov.sg/v2/public/api/collections/{id}/metadata"
INITIATE_URL = "https://api-open.data.gov.sg/v1/public/api/datasets/{id}/initiate-download"
POLL_URL = "https://api-open.data.gov.sg/v1/public/api/datasets/{id}/poll-download"

GEBIZ = "d_acde1106003906a75c3fa052592f2fcb"
ACRA_COLLECTION = 2          # "ACRA Information on Corporate Entities"

PAUSE_SECONDS = 3            # be polite: data.gov.sg limits requests without an API key

# data.gov.sg's firewall rejects Python's default "Python-urllib" identity with 403 Forbidden,
# so requests say who is asking, the way a browser or curl does.
HEADERS = {"User-Agent": "buyer-radar/0.1 (open data research; github.com/AbdelrahmanAbuReidy)"}


def open_url(url, timeout):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=timeout)


def get_json(url, attempts=5):
    """GET a JSON response, retrying with a growing wait if the server is busy or the
    connection drops (data.gov.sg reset one on 1 Nov 2026)."""
    for attempt in range(attempts):
        try:
            with open_url(url, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code in (429, 500, 502, 503, 504) and attempt < attempts - 1:
                time.sleep(10 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            if attempt < attempts - 1:
                time.sleep(10 * (attempt + 1))
                continue
            raise


def download(dataset_id, file_name):
    """Ask data.gov.sg to prepare a file, wait until it is ready, then save it gzipped."""
    meta = get_json(META_URL.format(id=dataset_id))["data"]
    get_json(INITIATE_URL.format(id=dataset_id))
    for _ in range(30):
        time.sleep(PAUSE_SECONDS)
        poll = get_json(POLL_URL.format(id=dataset_id))["data"]
        if poll.get("status") == "DOWNLOAD_SUCCESS":
            break
    else:
        raise RuntimeError(f"{dataset_id} was not ready to download in time")

    path = OUT_DIR / file_name
    with open_url(poll["url"], timeout=600) as response, gzip.open(path, "wb") as out:
        shutil.copyfileobj(response, out)

    return {
        "dataset_id": dataset_id,
        "name": meta["name"],
        "file": file_name,
        "source_updated_at": meta.get("lastUpdatedAt", ""),
        "downloaded_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "bytes_gzipped": path.stat().st_size,
    }


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # The basic ACRA register (d_3f960c10fed6145404ca7b821f263b87) is not downloaded: the
    # detailed collection holds the same entities and columns, plus industry and officers.
    jobs = [(GEBIZ, "gebiz_awards.csv.gz")]

    # The detailed collection's 27 files, named by their letter: "('N')" -> acra_detail_N
    collection = get_json(COLLECTION_URL.format(id=ACRA_COLLECTION))["data"]["collectionMetadata"]
    for dataset_id in collection["childDatasets"]:
        name = get_json(META_URL.format(id=dataset_id))["data"]["name"]
        letter = re.search(r"\('(.+?)'\)", name)
        suffix = re.sub(r"[^A-Za-z0-9]", "", letter.group(1)) if letter else dataset_id
        jobs.append((dataset_id, f"acra_detail_{suffix or 'other'}.csv.gz"))
        time.sleep(1)

    rows = []
    for number, (dataset_id, file_name) in enumerate(jobs, start=1):
        print(f"[{number}/{len(jobs)}] {file_name} ...", flush=True)
        rows.append(download(dataset_id, file_name))

    with open(MANIFEST, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    total = sum(r["bytes_gzipped"] for r in rows) / 1e6
    print(f"Done: {len(rows)} files, {total:.0f} MB gzipped. Manifest: {MANIFEST.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
