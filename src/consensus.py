"""Monthly aggregate equity quantities per AMC and ISIN, not NAV weights."""

import csv
from collections import Counter, defaultdict
from pathlib import Path
from datetime import timedelta
from src.bulletins import event

ACTIONS = ["కొత్తగా కొన్నవి", "వాటా పెంచినవి", "పూర్తిగా అమ్మినవి", "వాటా తగ్గించినవి"]


def rankings(rows, months):
    holdings = defaultdict(Counter)
    caps = {}
    labels = {}
    for r in rows:
        month, amc, isin = r["month"], r["amc"].strip(), r["isin"]
        if month not in months:
            continue
        if (
            not amc
            or not isin.startswith("INE")
            or len(isin) != 12
            or int(r["shares"]) < 0
        ):
            raise ValueError("Invalid equity")
        holdings[month, amc][isin] += int(r["shares"])
        caps[isin] = r["cap"]
        labels[isin] = r["name"]
    first, last = months
    houses = {a for m, a in holdings}
    if any(not holdings[m, a] for m in months for a in houses):
        raise ValueError("Incomplete AMC comparison")
    scores = defaultdict(Counter)
    for a in houses:
        old, new = holdings[first, a], holdings[last, a]
        for k in old.keys() | new.keys():
            x, y = old[k], new[k]
            if x == y:
                continue
            action = 0 if not x else 2 if not y else 1 if y > x else 3
            scores[caps[k], action][labels[k]] += 1
    return scores, houses


def monthly(now):
    if now.strftime("%Y-%m") == "2026-12": return  # November preview only
    import json

    end = now.date().replace(day=1) - timedelta(days=1)
    path = Path("data") / (end.strftime("%Y-%m") + ".json")
    if not path.exists():
        return
    d = json.loads(path.read_text())
    if d["month"] != end.strftime("%Y-%m") or len(d["tops"]) != 12:
        return
    for item in d["tops"]:
        cap = item["cap"] + " Cap"
        i = item["action"]
        top = item["stocks"][:4]
        yield event(
            f"{end}{cap}{i}",
            f"{end:%b %Y} • పోల్చగలిగిన AMCలు",
            cap,
            ACTIONS[i],
            [f"{name} • {count} AMCs" for name, count in top]
            + ["షేర్ల సంఖ్య ఆధారంగా • సమాన ర్యాంకుల్లో కొన్ని మాత్రమే"],
            "amcs.fund • AMC portfolios",
            "https://amcs.fund/month/" + d["month"],
        )
