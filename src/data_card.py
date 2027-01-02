"""Original, topic-specific vector art and directly labelled comparisons."""

from html import escape as esc


def scene(kind):
    if kind == "oil":
        shapes = """<circle cx="795" cy="320" r="167" fill="#ffd896"/>
        <path d="M0 435L265 378 430 432 721 402 1080 370V650H0" fill="#763c35"/>
        <g stroke="#171f27" stroke-width="16" fill="none">
        <path d="M220 535L392 245 532 535M265 455H493M313 374H452M380 290L490 453M635 218V516" />
        <path d="M120 320L647 186" stroke-width="43"/>
        <path d="M120 320L245 484M245 484L287 517" stroke-width="19"/>
        <path d="M598 146Q705 186 679 309L611 298Z" fill="#171f27"/>
        <path d="M622 530H754M911 521V365M961 519V316M1000 512V389" stroke-width="28"/>
        </g><path d="M0 508L276 485 643 506 1080 461V650H0" fill="#121f2d"/>"""
    elif kind == "bridge":
        shapes = (
            """<path d="M0 405H1080V650H0" fill="#165875"/>
        <g stroke="#faf2d5" stroke-width="5" fill="none">
        <path d="M0 326Q180 334 290 146Q550 515 815 146Q915 286 1080 312"/>
        <path d="M290 142V473M815 142V473" stroke-width="27"/>
        <path d="M0 365H1080" stroke-width="29"/>"""
            + "".join(
                f'<path d="M{x} {146 + 738 * ((x - 290) / 525) * (1 - (x - 290) / 525):.1f}V359"/>'
                for x in range(310, 810, 25)
            )
            + "</g>"
        )
    elif kind == "rates":
        shapes = (
            '<path fill="#ffdfa1" d="M200 293L540 140 880 293ZM215 490H865V525H215Z"/>'
            + "".join(
                f'<rect x="{x}" y="315" width="60" height="160" fill="#ffdfa1"/>'
                for x in range(250, 840, 105)
            )
        )
    else:
        text = {"trade": "TRADE", "price": "MARKETS", "order": "CONTRACT"}[kind]
        shapes = f'<text x="540" y="392" text-anchor="middle" font-size="155" fill="#fff" opacity=".28">{text}</text>'
    hue = "#e78142" if kind == "oil" else "#287291"
    return f"""<svg viewBox="0 0 1080 650" width="1080" height="650"><defs>
    <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#081828"/><stop offset=".6" stop-color="{hue}"/><stop offset="1" stop-color="#081828"/></linearGradient>
    <linearGradient id="fade" x2="0" y2="1"><stop stop-color="#081828" stop-opacity="0"/><stop offset="1" stop-color="#081828"/></linearGradient></defs>
    <rect width="1080" height="650" fill="url(#sky)"/>{shapes}
    <rect y="370" width="1080" height="280" fill="url(#fade)"/></svg>"""


def render(e, now, logo, brand):
    art = scene(e["visual"])
    badge = f'<img src="{logo}" class="logo">' if logo else ""
    chart = ""
    if e.get("chart"):
        a, b, left, right, unit = e["chart"]
        color = "#62f2bd" if b > a else "#ff8980"

        def bar(value, label):
            return f'<div class="row"><span>{esc(label)}</span><div class="track"><i style="width:{value / max(a, b) * 100:.2f}%"></i></div><b>{value:,.2f}</b></div>'

        chart = (
            f'<div class="unit">{esc(unit)} • {esc(e["metric"])}</div>'
            + bar(a, left)
            + bar(b, right)
        )
    else:
        color = "#ffce80"
        chart = f"<strong>{esc(e['metric'])}</strong>"
    lines = "".join(f'<div class="detail">{esc(x)}</div>' for x in e["lines"])
    return f"""<!doctype html><meta charset="utf-8"><style>
    *{{box-sizing:border-box}}body{{margin:0;background:#081828;color:white;width:1080px;height:1350px;font:bold 46px Arial,sans-serif}}
    header,main,footer{{position:absolute;left:60px;right:60px;display:flex;align-items:center;justify-content:space-between}}
    header{{top:25px;gap:20px}}header img{{width:110px}}time{{margin-left:auto;font-size:35px}}
    main{{bottom:148px;display:block}}small{{font-size:38px;color:#ffd591;text-transform:uppercase;letter-spacing:3px}}
    h1{{font-size:84px;line-height:1.12;margin:24px 0;display:flex;gap:24px;align-items:center;letter-spacing:-2px}}
    .logo{{width:154px;height:154px;background:white;padding:10px;object-fit:contain;border-radius:20px}}
    strong{{display:block;color:{color};font-size:84px}}.detail{{margin-top:20px;font-size:50px;line-height:1.18}}
    .unit{{color:{color};margin-bottom:12px}}.row{{display:flex;gap:25px;align-items:center;height:86px}}
    .row span{{width:266px;font-size:42px}}.row b{{min-width:180px;text-align:right;font-size:58px}}
    .track{{flex:1;background:#223747}}i{{display:block;height:44px;background:#859eb3}}
    .row+.row i{{background:{color}}}
    footer{{bottom:46px;padding-top:21px;border-top:2px solid #567285;font-size:34px;color:#d3e5ed}}
    </style>{art}<header><img src="{brand}">Stock Purse<time>{now:%d %b %Y}</time></header>
    <main><small>{esc(e["tag"])}</small><h1>{badge}{esc(e["name"])}</h1>{chart}{lines}</main>
    <footer>Source • {esc(e["source"])}<span>@stockpurseindia</span></footer>
    <script>let m=document.querySelector('main'),h=document.querySelector('h1');
    for(let n=83;n>=52 && (m.offsetHeight>725||m.scrollWidth>960);n--)h.style.fontSize=n+'px';
    if(m.scrollWidth>960||m.offsetHeight>790)document.body.style.height='1400px'</script>"""
