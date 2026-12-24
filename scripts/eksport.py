#!/usr/bin/env python3
"""Eksport wydarzeń kawak.pl do publicznej kopii archiwum.

Użycie:
    python3 scripts/eksport.py           # przyrostowo (tylko zmiany)
    python3 scripts/eksport.py --pelny   # pełny eksport od zera

Dane pobiera narzędziem MCP `export_events` kawak.pl przez lokalny
klient konektora Muse (sekret zostaje poza repozytorium).
Ścieżkę klienta można nadpisać zmienną KAWAK_MCP_CLIENT.
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
CLIENT = Path(os.environ.get(
    "KAWAK_MCP_CLIENT",
    str(Path.home() / "workspace/custom-connectors/custom.kawak/bin/client.py"),
))
PAGE = 500
CSV_FIELDS = [
    "id", "slug", "title", "dtstart", "dtend", "venue_name", "address",
    "price", "ticket_url", "poster_url", "category_name", "fb_id",
    "status", "series_slug", "series_name", "published_at",
    "created_at", "updated_at",
]


def call_export(offset, since=None):
    args = {"offset": offset, "limit": PAGE}
    if since:
        args["since"] = since
    with tempfile.NamedTemporaryFile(
        "w", suffix=".json", delete=False, encoding="utf-8"
    ) as fh:
        json.dump(args, fh)
        args_path = fh.name
    try:
        proc = subprocess.run(
            [sys.executable, str(CLIENT), "call-tool",
             "--name", "export_events", "--arguments-file", args_path],
            capture_output=True, text=True, timeout=180,
        )
    finally:
        os.unlink(args_path)
    if proc.returncode != 0:
        raise SystemExit(f"export_events nie powiódł się: {proc.stderr.strip()}")
    result = json.loads(proc.stdout)
    return json.loads(result["content"][0]["text"])


def fetch_all(since=None):
    events, deleted, offset = [], [], 0
    while True:
        page = call_export(offset, since)
        events.extend(page.get("events", []))
        deleted = page.get("deleted", [])
        offset += page.get("returned", 0)
        if offset >= page.get("total", 0) or page.get("returned", 0) == 0:
            return events, deleted


def clean(event):
    event = dict(event)
    content = event.get("content")
    if isinstance(content, str):
        content = re.sub(r'\sdata-secret\s*=\s*"[^"]*"', "", content)
        content = re.sub(r"\sdata-secret\s*=\s*'[^']*'", "", content)
        content = re.sub(r"secret=[^&\s\"'<>]+", "secret=", content)
        event["content"] = content
    return event


def load_existing():
    by_id = {}
    for path in sorted((ROOT / "wydarzenia").glob("*.json")):
        for event in json.loads(path.read_text(encoding="utf-8")):
            by_id[event["id"]] = event
    return by_id


def write_all(events, now):
    events = sorted(events, key=lambda e: (e.get("dtstart") or "", e["id"]))
    by_year = {}
    for event in events:
        year = (event.get("dtstart") or "")[:4]
        if not year.isdigit():
            year = "inne"
        by_year.setdefault(year, []).append(event)

    out_dir = ROOT / "wydarzenia"
    out_dir.mkdir(exist_ok=True)
    for old in out_dir.glob("*.json"):
        if old.stem not in by_year:
            old.unlink()
    for year, items in sorted(by_year.items()):
        (out_dir / f"{year}.json").write_text(
            json.dumps(items, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
        )

    with open(ROOT / "wydarzenia.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(events)

    counts = Counter((e.get("dtstart") or "")[:4] for e in events)
    dates = [e["dtstart"][:10] for e in events if e.get("dtstart")]
    meta = {
        "ostatnia_aktualizacja": now.strftime("%Y-%m-%d %H:%M:%S"),
        "razem": len(events),
        "lata": dict(sorted(counts.items())),
        "zakres": [min(dates), max(dates)] if dates else [],
        "zrodlo": "https://kawak.pl",
    }
    (ROOT / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    write_readme(meta)
    return meta


def write_readme(meta):
    years = "\n".join(
        f"- [{year}](wydarzenia/{year}.json) — {count} wydarzeń"
        for year, count in meta["lata"].items()
    )
    zakres = " – ".join(meta["zakres"])
    (ROOT / "README.md").write_text(f"""# Archiwum wydarzeń kawak.pl

Publiczna kopia wszystkich wydarzeń z kalendarza Gorzowa Wielkopolskiego
[kawak.pl](https://kawak.pl) — minionych i nadchodzących. Kronika miasta
dla każdego, zabezpieczenie na wypadek, gdyby baza strony zginęła przy
kolejnych przenosinach.

## Zawartość

- **{meta['razem']} wydarzeń**, zakres dat: {zakres}
- Ostatnia aktualizacja: {meta['ostatnia_aktualizacja']} (Europe/Warsaw)

{years}

- [wydarzenia.csv](wydarzenia.csv) — wszystkie wydarzenia w jednym pliku
  CSV (bez opisów), do arkusza kalkulacyjnego.
- Pliki JSON zawierają pełne pola: tytuł, daty, miejsce, adres, cenę,
  kategorię, opis organizatora, link do biletów/wydarzenia i `poster_url`
  (link do plakatu na kawak.pl; same plakaty nie są w repozytorium).

## Aktualizacja

Kopia jest aktualizowana przyrostowo raz w tygodniu: skrypt
[`scripts/eksport.py`](scripts/eksport.py) pobiera z kawak.pl tylko
wydarzenia nowe i zmienione od poprzedniego eksportu, scala je po `id`
i usuwa skasowane w bazie. Pełny eksport od zera: `--pelny`.

## Prawa

Opisy wydarzeń pochodzą od organizatorów i są tu przytoczone 1:1 tak,
jak opublikowano je na kawak.pl. Prawa do opisów i plakatów należą do
ich autorów/organizatorów; kopia służy dokumentowaniu historii wydarzeń
w Gorzowie Wielkopolskim.
""", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pelny", action="store_true",
                        help="pełny eksport zamiast przyrostowego")
    args = parser.parse_args()
    now = datetime.now(ZoneInfo("Europe/Warsaw")).replace(tzinfo=None)

    meta_path = ROOT / "meta.json"
    if args.pelny or not meta_path.exists():
        fetched, _ = fetch_all()
        by_id = {e["id"]: clean(e) for e in fetched}
        mode = "pelny"
        changed = len(by_id)
    else:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        last = datetime.strptime(meta["ostatnia_aktualizacja"],
                                 "%Y-%m-%d %H:%M:%S")
        since = (last - timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S")
        fetched, deleted = fetch_all(since)
        by_id = load_existing()
        changed = 0
        for event in fetched:
            event = clean(event)
            if by_id.get(event["id"]) != event:
                by_id[event["id"]] = event
                changed += 1
        for item in deleted:
            if by_id.pop(item["id"], None) is not None:
                changed += 1
        mode = "przyrostowy"

    meta = write_all(list(by_id.values()), now)
    print(json.dumps({"tryb": mode, "zmienionych": changed, **meta},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
