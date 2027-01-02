from src.copy_text import english, filing_brief, filing_line
from pathlib import Path
import re
from html import escape as esc


def asset(name):
    return (Path(__file__).resolve().parents[1] / "assets" / name).as_uri()


def news_art(e):
    import colorsys
    from PIL import Image, ImageOps
    root = Path(__file__).resolve().parents[1] / "assets"
    symbol = e.get("symbol") or ""
    subject = e["metric"]
    photo = {"M&A Update": "bank-loan-handover", "Stake Update": "market",
             "Corporate Action": "boardroom-real"}.get(subject, "stock-exchange")
    background = root / (photo + ".jpg")
    portrait = ""
    if re.fullmatch(r"[A-Z0-9&_.-]{1,35}", symbol) and symbol not in (".", ".."):
        folder = root / "companies" / symbol
        if (folder / "background.jpg").is_file():
            background = folder / "background.jpg"
        # Only use a curated portrait for the named executive in the filing.
        if (folder / "ceo.jpg").is_file() and (folder / "ceo.txt").is_file():
            person = (folder / "ceo.txt").read_text().strip()
            if len(person) > 5 and person.casefold() in " ".join(e["lines"]).casefold():
                portrait = f'<img class="portrait" src="{(folder / "ceo.jpg").as_uri()}">'
    with Image.open(background) as im:
        sample = ImageOps.fit(im.convert("RGB"), (108, 68))
        pixels = list(sample.crop((0, 0, 108, 26)).getdata())
    def luminance(rgb):
        def linear(v):
            v /= 255
            return v / 12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
        return sum(w * linear(c) for w,c in zip((.2126,.7152,.0722),rgb))
    def contrast(a,b):
        x,y = sorted((luminance(a),luminance(b)))
        return (y+.05)/(x+.05)
    def color(h,l,s):
        return tuple(round(c*255) for c in colorsys.hls_to_rgb(h%1,l,s))
    avg = [sum(c)/len(c)/255 for c in zip(*pixels)]
    hue, light, _ = colorsys.rgb_to_hls(*avg)
    pale = light > .58
    bg = color(hue, .955 if pale else .095, .50)
    ink = color(hue, .09 if pale else .985, .5)
    accent = next((c for i in range(16)
                   if contrast(bg, c := color(hue+.50, .38-i*.02 if pale else .62+i*.02, .94)) >= 5), ink)
    def css(c):
        return "#%02x%02x%02x" % c
    return background.as_uri(), portrait, css(bg), css(ink), css(accent)


def card(e, now, logo):
    name, metric, tag, lines = e["name"], e["metric"], e["tag"], e["lines"]
    name, metric, tag = map(english, (name, metric, tag))
    lines = [english(line) for line in lines]
    if e.get("visual"):
        from src.data_card import render
        return render(e,now,logo,asset("brand.png"))
    copper = e.get("art") == "copper" and e.get("key") == "us-copper-2026-12-30"
    if logo:
        name = re.sub(r"(?i)\s+(?:limited|ltd\.?)$", "", name)
    art = "market"
    if copper:
        art = "copper"
    elif " Deal" in tag:
        art = "bank-loan-handover"
    elif e.get("growth") or "IPO" in tag or e["source"].startswith("BSE"):
        art = "stock-exchange"
    elif "News Update" in tag:
        art = "boardroom-real"
    hero = asset(art + ".jpg")
    head = esc(name)
    accent = "#ffbc82" if copper else "#ffe299"
    label = tag
    info = ""
    if tag == "IPO Update" and lines and lines[-1].endswith(" IST NSE Update"):
        label += " • Checked " + lines.pop().removesuffix(" NSE Update")
    if "News Update" in tag and lines:
        brief = filing_brief(lines[0], metric)
        line = " — ".join(brief[:2]) if brief else filing_line(lines[0])
        if not line or len(line) > 195 or len(line.split()) < 5 or re.search(
            r"(?i)read the linked filing|refer to (?:the )?attachment|please find enclosed", line
        ):
            raise ValueError("Hold for a verified concise filing headline")
        subject = re.sub(r"(?i)\s+(limited|ltd\.?)$", "", name)
        line = re.sub(r"^" + re.escape(subject) + r"(?: Limited| Ltd\.?)?\s+", "", line, flags=re.I)
        line = re.sub(r"^completed the acquisition of an additional ", "bought another ", line, flags=re.I)
        photo, portrait, bg, ink, accent = news_art(e)
        badge = f'<img class="issuer" src="{esc(logo)}">' if logo else ""
        line = re.sub(r"\s+on " + now.strftime("%B") + r" 0?" + str(now.day) + ", " + str(now.year) + r"\.?$", "", line)
        if line.startswith("bought another "):
            line = re.sub(r"\s+(?:Private Limited|Limited|Ltd\.?)\.?$", "", line)
        highlight = re.compile(r"(?i)(\b(?:bought another|completed the acquisition|approved|acquires?|merger|demerger|received|acquired|allotted|signed)\b|(?:₹|Rs\.?\s*)?[\d,]+(?:\.\d+)?(?:%| crore| lakh))")
        title = "".join(f"<em>{esc(word)}</em>" if i % 2 else esc(word)
                        for i, word in enumerate(highlight.split(line)))
        deal = re.fullmatch(r"bought another ([\d.]+%) equity stake in (.+)", line, re.I)
        if deal:
            title = f'acquired an additional<br><em>{esc(deal[1])} equity stake</em><br>in {esc(deal[2])}'
        return f"""<!doctype html><meta charset="utf-8"><style>
        *{{box-sizing:border-box}}body{{margin:0;background:{bg};color:{ink};font:700 36px Arial,sans-serif;width:1080px;height:1350px;position:relative}}
        .photo,.wash{{position:absolute;bottom:0;width:1080px;height:680px;object-fit:cover}}
        .wash{{background:linear-gradient({bg} 9%,transparent 34%,transparent 73%,{bg} 91%)}}
        header,footer,main{{position:absolute;left:60px;right:60px}}
        header,footer,section{{display:flex;align-items:center;gap:22px}}
        header{{top:35px;padding-bottom:30px;border-bottom:2px solid {ink}44}}header img{{width:102px}}
        span{{margin-left:auto;font-size:34px;color:{ink}}}
        main{{top:219px}}section{{gap:36px}}b{{font:900 96px/1.02 Arial,sans-serif;letter-spacing:-3px;text-wrap:balance;color:{ink}}}
        h1{{font:700 86px/1.13 Arial,sans-serif;letter-spacing:-2px;margin:30px 0 0;text-wrap:balance}}
        em{{color:{accent};font-style:normal}}h1 em:first-child:not(:has(~ em)){{font-size:1.18em}}
        .issuer{{flex:none;width:216px;height:216px;padding:13px;background:white;border-radius:36px;object-fit:contain;box-shadow:0 8px 35px #00111580}}
        footer{{bottom:22px;font-size:34px;background:{bg}}}footer:before{{content:'';height:36px;width:8px;background:{accent}}}
        .portrait{{position:absolute;right:60px;bottom:133px;width:325px;height:325px;object-fit:cover;border:7px solid {ink};border-radius:50%}}
        </style><img class="photo" src="{photo}"><div class="wash"></div>{portrait}
        <header><img src="{asset('brand.png')}">Stock Purse<span>{now:%d %b %Y}</span></header>
        <main><section>{badge}<b>{esc(subject)}</b></section><h1>{title}</h1></main>
        <footer>Source • {esc(e['source'])}<span>@stockpurseindia</span></footer>
        <script>const h=document.querySelector('h1'),m=h.parentNode,b=document.querySelector('b');
        for(let n=95;n>=49&&(b.offsetHeight>220||m.scrollWidth>960);n--)b.style.fontSize=n+'px';
        for(let n=85;n>=48&&(m.offsetHeight>508||m.scrollWidth>960);n--)h.style.fontSize=n+'px';
        if(m.offsetHeight>508||m.scrollWidth>960)document.body.style.height='1400px';</script>"""
    if copper:
        head = "US Tariff on<br>Refined Copper"
        info = '<div class="pair"><div>January 2027<b>15%</b></div><div>January 2028<b>30%</b></div></div>'
    elif tag in ("Market Open", "Market Close", "Pre-Market • Indicative"):
        head = {
            "Market Open": "Market Open",
            "Market Close": "Market Close",
            "Pre-Market • Indicative": "Pre-Market",
        }[tag]
        label = (
            "INDIA  /  VS PREVIOUS CLOSE"
            if tag != "Pre-Market • Indicative"
            else "INDIA  /  INDICATIVE"
        )
        if name.startswith("Indices • "):
            label += " • " + name.split(" • ")[1]
        for index, value, delta, points, pct in e["moves"][:2]:
            direction = "up" if delta > 0 else "down" if delta < 0 else "flat"
            path = {
                "up": "M8 72L36 44L53 61L87 21M55 21H87V53",
                "down": "M8 24L36 52L53 35L87 75M55 75H87V43",
                "flat": "M10 48H86M64 26L86 48L64 70",
            }[direction]
            info += f"""<div class="row {direction}">
              <svg viewBox="0 0 96 96" role="img" aria-label="{direction}">
                <path d="{path}" stroke="currentColor" stroke-width="11" fill="none"
                  stroke-linejoin="round" stroke-linecap="round"/>
              </svg>
              <div class="level">{esc(index)}<b>{esc(value)}</b></div>
              <div class="move">{esc(points)} <small>pts</small><strong>{esc(pct)}</strong></div>
            </div>"""
    else:
        if logo:
            head = f'<div class="company"><img src="{logo}"><span>{head}</span></div>'
        info = f'<div class="metric">{esc(metric)}</div>'
        if e.get("growth"):
            info += f'<div class="note up">↗ {esc(e["growth"])}</div>'
            info += "".join(f'<div class="note">{esc(row)}</div>' for row in lines)
        elif " Deal" in tag and lines:
            side, amount = metric.split(" • ")
            action = {"Buy": "Bought", "Sell": "Sold"}[side]
            info = f'<div class="note">{esc(lines[0])}</div><div class="trade">{action} <b>{esc(amount)}</b></div>'
            if len(lines) > 1:
                info += f'<div class="note">{esc(lines[1])}</div>'
        else:
            for row in lines[:2]:
                if len(row) <= 55:
                    info += f'<div class="note">{esc(row)}</div>'
    return f'''<!doctype html><meta charset="utf-8"><style>
    *{{box-sizing:border-box}} body{{margin:0;width:1080px;height:1350px;background:#051719;color:white;font:700 48px Arial,sans-serif}}
    .art{{width:100%;height:800px;object-fit:cover;object-position:center 52%;position:absolute}}
    .shade{{position:absolute;inset:0;background:linear-gradient(#001115db,transparent 23%,transparent 35%,#051719 59%)}}
    header,footer{{position:absolute;left:54px;right:54px;display:flex;align-items:center;gap:20px}}
    header{{top:38px;text-shadow:0 2px 9px #000}}header img{{width:126px;height:126px}}time{{margin-left:auto;font-size:37px}}
    main{{position:absolute;left:60px;right:60px;bottom:153px;background:linear-gradient(transparent,#051719d9 23%,#051719);padding-top:30px}}
    .tag{{font-size:38px;color:{accent};letter-spacing:2px;border-left:10px solid {accent};padding-left:20px;text-transform:uppercase}}
    h1{{font-size:99px;line-height:1.26;margin:32px 0 23px;letter-spacing:-2px;overflow-wrap:normal}}
    .pair,.row,.company{{display:flex;align-items:center;justify-content:space-between;gap:24px}}
    .pair div{{width:50%;border-top:3px solid #829591;padding-top:25px;font-size:53px}}
    .pair b{{display:block;color:{accent};font-size:139px;letter-spacing:-5px}}
    .up{{color:#50f5ae;--wash:#103c33}}.down{{color:#ff696d;--wash:#401f29}}.flat{{color:#d1dce4;--wash:#24363a}}
    .row{{border-top:2px solid #496061;padding:21px 0;gap:28px;white-space:nowrap;font-variant-numeric:tabular-nums}}
    .row svg{{width:138px;height:138px;flex:none;padding:19px;background:var(--wash);border-radius:34px}}
    .level{{color:#cbdcda;font-size:44px}}.level b{{display:block;color:white;font-size:76px;letter-spacing:-2px}}
    .move{{margin-left:auto;text-align:right;font-size:63px;letter-spacing:-1px}}.move small{{font-size:41px}}
    .move strong{{display:block;font-size:52px;margin-top:4px}}
    .company{{justify-content:flex-start}}.company img{{width:182px;height:182px;background:white;padding:12px;object-fit:contain;border-radius:24px}}
    .trade{{display:flex;justify-content:space-between;align-items:center;font-size:60px;border-block:2px solid #54706b;margin-top:20px;padding:12px 0}}
    .trade b{{font-size:92px;color:{accent};letter-spacing:-3px}}
    .metric{{font-size:78px;color:{accent};line-height:1.3}}.note{{font-size:53px;line-height:1.36;margin-top:16px}}
    footer{{border-top:2px solid #54706b;padding-top:27px;bottom:43px;font-size:36px;color:#d5e5df;justify-content:space-between}}
    </style><img class="art" src="{hero}"><div class="shade"></div>
    <header><img src="{asset("brand.png")}">Stock Purse<time>{now:%d %b %Y}</time></header>
    <main><div class="tag">{esc(label)}</div><h1>{head}</h1>{info}</main>
    <footer>Source • {esc(e["source"])}<span>@stockpurseindia</span></footer>
    <script>const m=document.querySelector('main'),h=document.querySelector('h1');
    for(let n=98;(m.offsetHeight>700||m.scrollWidth>m.clientWidth)&&n>=55;n-=2)h.style.fontSize=n+'px';
    if(m.offsetHeight>820||m.scrollWidth>m.clientWidth)document.body.style.height='1400px';</script>'''
