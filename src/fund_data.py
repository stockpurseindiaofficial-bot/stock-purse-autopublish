import json, requests, time, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote
from collections import Counter

BASE = "https://amcs.fund/api/v1/"
local = threading.local()


def read(path):
    if not hasattr(local, "s"):
        local.s = requests.Session()
    for i in range(3):
        try:
            r = local.s.get(BASE + path, timeout=15)
            if r.status_code == 429:
                time.sleep(int(r.headers.get("Retry-After", 30)))
            r.raise_for_status()
            return r.json()["data"]
        except Exception:
            if i == 2:
                raise
            time.sleep(2**i)


def collect():
    d = read("stocks")
    month = d["month"]
    folder = Path("out") / month
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.json").write_text(json.dumps(d))
    rows = [dict(zip(d["cols"], r)) for r in d["rows"]]

    def one(row):
        k = row["key"]
        file = folder / (quote(k, safe="") + ".json")
        if file.exists():
            return
        try:
            data = read("stock/" + quote(k, safe=""))
            assert data["month"] == month and data["stock"]["isin"] == row["isin"]
            file.write_text(json.dumps(data))
            time.sleep(0.15)
        except Exception as e:
            print("missing", k, str(e)[:80], flush=True)

    rows.sort(
        key=lambda x: max(x["new_in"] or 0, x["exits"] or 0, x["n_amc"] / 4),
        reverse=True,
    )
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, rows))


def report(folder):
    d = json.loads((folder / "index.json").read_text())
    month = d["month"]
    result = []
    skipped = Counter()
    missing = []
    houses = set()
    for row in d["rows"]:
        k, isin, name, _, _, cap = row[:6]
        file = folder / (quote(k, safe="") + ".json")
        if not file.exists():
            missing.append(k)
            continue
        a = json.loads(file.read_text())
        if cap not in ("Large", "Mid", "Small") or not isin.startswith("INE"):
            skipped["unclassified"] += 1
            continue
        old, new = Counter(), Counter()
        unknown = set()
        for r in a["holders"]:
            h = r["amc"]
            new[h] += r["qty"]
            if r.get("dq") is None:
                unknown.add(h)
            else:
                old[h] += r["qty"] - r["dq"]
        for r in a["exits"]:
            old[r["amc"]] += r["qty_prev"]
        groups = [[], [], [], []]
        for h in set(old) | set(new):
            houses.add(h)
            if h in unknown or old[h] < 0:
                skipped["uncertain_pairs"] += 1
                continue
            x, y = old[h], new[h]
            if x != y:
                groups[0 if not x else 2 if not y else 1 if y > x else 3].append(h)
        result.append(
            dict(
                key=k,
                isin=isin,
                name=name,
                cap=cap,
                counts=list(map(len, groups)),
                groups=[sorted(g) for g in groups],
            )
        )
    print(
        "coverage",
        len(result),
        len(houses),
        skipped,
        "missing",
        len(missing),
        missing[:6],
    )
    tops = []
    for cap in ("Large", "Mid", "Small"):
        for i in range(4):
            ranked = sorted(
                [x for x in result if x["cap"] == cap and x["counts"][i]],
                key=lambda x: (-x["counts"][i], x["name"]),
            )
            if not ranked:
                continue
            print(cap, i, [(x["key"], x["counts"][i]) for x in ranked[:5]])
            tops.append(
                dict(
                    cap=cap,
                    action=i,
                    stocks=[
                        (x["name"], x["counts"][i])
                        for x in ranked
                        if x["counts"][i]
                        >= ranked[min(3, len(ranked) - 1)]["counts"][i]
                    ],
                )
            )
    (folder / "analysis.json").write_text(json.dumps(result, ensure_ascii=False))
    if missing or len(tops) != 12:
        raise ValueError("Missing stock data")
    return dict(
        month=month,
        previous=d["prev_month"],
        coverage=len(result),
        skipped=skipped,
        tops=tops,
    )


def refresh():
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo

    end = datetime.now(ZoneInfo("Asia/Kolkata")).date().replace(day=1) - timedelta(
        days=1
    )
    month = end.strftime("%Y-%m")
    if read("manifest")["latest"] != month:
        return
    target = Path("data") / (month + ".json")
    if target.exists():
        return
    meta = read("month/" + month)
    prev = read("month/" + meta["prev"])
    for obj in [meta, prev]:
        if len(obj["amcs"]) != obj["totals"]["n_amcs"] or any(
            a["partial"] for a in obj["amcs"]
        ):
            raise ValueError("Incomplete source")
    collect()
    data = report(Path("out") / month)
    if data["previous"] != meta["prev"]:
        raise ValueError("Period mismatch")
    data["totals"] = meta["totals"]
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    refresh()
