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
    end = now.date().replace(day=1) - timedelta(days=1)
    prev = end.replace(day=1) - timedelta(days=1)
    months = [d.strftime("%Y-%m") for d in [prev, end]]
    path = Path("data") / (months[-1] + ".csv")
    if not path.exists():
        print("::warning::Awaiting consolidated AMC disclosures", months[-1])
        return
    with path.open(encoding="utf-8-sig") as f:
        scores, houses = rankings(csv.DictReader(f), months)
    if len(houses) < 2:
        raise ValueError("Not a multi-AMC snapshot")
    for cap in ["Large Cap", "Mid Cap", "Small Cap"]:
        for i, label in enumerate(ACTIONS):
            top = sorted(scores[cap, i].items(), key=lambda pair: (-pair[1], pair[0]))[
                :4
            ]
            if top:
                yield event(
                    f"{end}{cap}{i}",
                    f"{end:%b %Y} • {len(houses)} ఫండ్ హౌస్‌లు",
                    cap,
                    label,
                    [f"{name} • {count} AMCs" for name, count in top],
                    "AMC disclosures • AMFI",
                    f"https://github.com/stockpurseindiaofficial-bot/stock-purse-autopublish/blob/main/{path}",
                )
