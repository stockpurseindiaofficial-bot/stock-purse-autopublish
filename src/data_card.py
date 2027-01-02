"""Use editorial photo backgrounds only. Keep data labels as real text."""
from html import escape as esc
from pathlib import Path


def scene(kind):
    photos={"oil":"oil-field","bridge":"bridge-site","order":"bank-loan-handover",
            "price":"stock-exchange","rates":"boardroom-real","trade":"bank-loan-handover"}
    path=Path(__file__).resolve().parents[1]/"assets"/(photos[kind]+".jpg")
    if not path.is_file():
        raise ValueError("No editorial photograph")
    return f'<img class="hero" src="{path.as_uri()}"><div class="wash"></div>'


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
    .hero,.wash{{position:absolute;width:1080px;height:715px;object-fit:cover}}
    .wash{{background:linear-gradient(#081828ba,transparent 28%,transparent 57%,#081828 99%)}}
    main{{background:linear-gradient(transparent,#081828 25%)}}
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
