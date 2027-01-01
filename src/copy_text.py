"""One English visual and a Telugu-first bilingual caption per bulletin."""

import re

TEL = re.compile(r"[\u0c00-\u0c7f]")
TERMS = {
    "రేపటి IPO": "Upcoming IPO",
    "రేపు Open అవుతోంది": "Opens tomorrow",
    "ఈరోజు Open అవుతోంది": "Opens today",
    "ఈరోజే Last Day": "Closes today",
    "Bidding ఇంకా Open ఉంది": "Bidding open",
    "మార్కెట్ ఓపెనింగ్": "Market Open",
    "మార్కెట్ క్లోజింగ్": "Market Close",
    " వరకు Subscription": " • Subscription",
    "Share count ఆధారంగా • Tiesలో కొన్ని మాత్రమే": "By share count • Selected ties",
}
TOPICS = {
    "New Order": "కొత్త ఆర్డర్‌పై వివరాలు వెల్లడించింది",
    "Investor Filing": "ఇన్వెస్టర్ లావాదేవీపై వివరాలు వెల్లడించింది",
    "Stake Update": "వాటాకు సంబంధించిన వివరాలు వెల్లడించింది",
    "M&A Update": "విలీనం లేదా కొనుగోలుపై అప్‌డేట్ ఇచ్చింది",
    "Corporate Action": "కార్పొరేట్ యాక్షన్‌పై అప్‌డేట్ ఇచ్చింది",
    "Pharma Update": "ఫార్మా రంగానికి సంబంధించిన అప్‌డేట్ ఇచ్చింది",
    "RBI Update": "కొత్త వివరాలు విడుదల చేసింది",
    "Regulatory Update": "నిబంధనలపై అప్‌డేట్ ఇచ్చింది",
    "Debt Update": "రుణాలపై అప్‌డేట్ ఇచ్చింది",
    "Fresh Entry": "ఫండ్లు కొత్తగా కొన్న స్టాక్స్",
    "Stake Increased": "ఫండ్లు వాటా పెంచిన స్టాక్స్",
    "Complete Exit": "ఫండ్లు పూర్తిగా ఎగ్జిట్ అయిన స్టాక్స్",
    "Stake Reduced": "ఫండ్లు వాటా తగ్గించిన స్టాక్స్",
}
MARKETS = {
    "Market Open": ("ఓపెనింగ్", "Market Open"),
    "Market Close": ("క్లోజింగ్", "Market Close"),
    "Pre-Market • Indicative": ("ప్రీ మార్కెట్ అంచనా", "Pre-market indicative"),
}


def english(text):
    for old, new in TERMS.items():
        text = text.replace(old, new)
    if TEL.search(text):
        raise ValueError("Missing English artwork translation")
    return text


def headlines(e):
    tag, metric = english(e["tag"]), english(e["metric"])
    name = re.sub(r"(?i)\s+(limited|ltd\.?)$", "", e["name"]).strip()
    lines = [english(s) for s in e["lines"]]
    if tag in MARKETS:
        te, en = MARKETS[tag]
        moves = e["moves"][:2]

        def points(m):
            index = {"NIFTY 50": "నిఫ్టీ 50", "NIFTY BANK": "బ్యాంక్ నిఫ్టీ"}.get(m[0], m[0])
            verb = "పెరిగింది" if m[2] > 0 else "తగ్గింది" if m[2] < 0 else "మారలేదు"
            return (
                f"{index} {abs(m[2]):,.2f} పాయింట్లు {verb}" if m[2] else f"{index} {verb}"
            )

        return (
            te + " • " + ". ".join(map(points, moves)) + ".",
            en + " vs previous close\n" + "\n".join(lines[:2]),
            lines[2:],
        )
    if "IPO" in tag:
        te = {
            "Opens tomorrow": "రేపు ఓపెన్ అవుతుంది",
            "Opens today": "ఇవాళ ఓపెన్ అవుతోంది",
            "Closes today": "బిడ్ వేయడానికి ఇవాళే చివరి రోజు",
            "Bidding open": "బిడ్డింగ్ కొనసాగుతోంది",
        }.get(metric)
        if not te:
            te = metric.split("×")[0] + " రెట్లు సబ్‌స్క్రైబ్ అయింది"
        return f"{name} IPO • {te}.", f"{name} IPO • {metric}", lines
    if " Deal" in tag:
        side, amount = metric.split(" • ")
        verb = "కొంది" if side == "Buy" else "అమ్మింది"
        return (
            f"{lines[0]} {amount} విలువైన {name} షేర్లు {verb}.",
            f"{tag} • {name} • {metric}",
            lines,
        )
    if metric == "Net Flows":
        return (
            "క్యాష్ మార్కెట్‌లో విదేశీ, దేశీయ ఇన్వెస్టర్ల నికర లావాదేవీలు.",
            "Provisional cash market net flows",
            lines,
        )
    if "AMC Tracker" in tag:
        return f"{name} • {TOPICS[metric]}", f"{tag} • {name} • {metric}", lines
    if "News Update" in tag:
        text = lines[0] if lines else ""
        deal = re.search(
            r"completed the acquisition of 100% control of ([A-Z][^,;]{2,45}),", text
        )
        if (
            metric == "M&A Update"
            and deal
            and not re.search(r"not |yet to |never ", text, re.I)
        ):
            target = deal[1]
            return (
                f"{name} గ్రూప్ {target}పై 100% కంట్రోల్ తీసుకుంది.",
                f"{name} group acquired 100% control of {target}.",
                [],
            )
        for pattern, te, en in [
            (r"\bdemerger\b", "డీమెర్జర్", "demerger"),
            (r"\bmerger\b", "విలీనం", "merger"),
            (r"\bacquisition\b", "అక్విజిషన్", "acquisition"),
            (r"scheme of arrangement", "కంపెనీ పునర్వ్యవస్థీకరణ", "scheme of arrangement"),
            (r"buy.?back", "బైబ్యాక్", "buyback"),
            (r"stock split|sub.division of shares", "స్టాక్ స్ప్లిట్", "stock split"),
            (r"\bUS ?FDA\b", "US FDA", "US FDA"),
        ]:
            if metric in (
                "M&A Update",
                "Corporate Action",
                "Pharma Update",
            ) and re.search(pattern, text, re.I):
                return f"{name} {te}పై అప్‌డేట్ ఇచ్చింది.", f"{name} • {en} update", lines
    return (
        f"{name} {TOPICS.get(metric, 'కొత్త అప్‌డేట్ ఇచ్చింది')}.",
        f"{name} • {metric}",
        lines,
    )


def caption(e, limit=500):
    te, en, extra = headlines(e)
    suffix = f"\n\nSource • {e['source']}\n{e['url']}"

    def fits(s):
        # Reserve both languages and the source before adding detail.
        text = s + suffix
        return len(text) <= limit and (
            limit != 280
            or sum(1 + (ord(c) > 4351 and c not in "•–—") for c in text) <= 280
        )

    body = te + "\n\n" + en
    if not fits(body) and e.get("moves"):
        body = MARKETS[e["tag"]][0] + " • గత క్లోజ్‌తో పోలిక\n\n" + en
    if not fits(body):
        short = e.get("symbol") or e["name"]
        metric = english(e["metric"])
        body = f"{short} • {TOPICS.get(metric, 'తాజా అప్‌డేట్')}\n\n{short} • {metric}"
    if (
        not fits(body)
        or not TEL.search(body.split("\n\n")[0])
        or not re.search("[a-zA-Z]", body.split("\n\n")[1])
    ):
        raise ValueError("Bilingual caption cannot fit")
    for line in extra:
        if fits(body + "\n" + line):
            body += "\n" + line
    return (
        re.sub(
            r"(?i)\b(?:post(?:ed)? with|made with|created with|generated by) AI\b",
            "",
            body,
        ).strip()
        + suffix
    )
