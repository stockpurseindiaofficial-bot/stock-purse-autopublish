import base64, hashlib, html, io, json, os, re, subprocess, time
from pathlib import Path
from urllib.parse import quote
import requests
from PIL import Image
from src.card_renderer import _shell, _render_html_to_png
from config import settings as cfg
from src.publishers.x_publisher import publish_via_buffer
from src.publishers.meta_publisher import publish_to_instagram, publish_to_facebook_page
from src.publishers.threads_publisher import publish_to_threads


def logo(symbol):
    if not symbol:
        return ""
    if not re.fullmatch("[A-Z0-9&_.-]{1,35}", symbol):
        raise ValueError("Invalid symbol")
    path = Path("assets/logos") / (symbol + ".png")
    if path.is_file():
        data = path.read_bytes()
    else:
        if symbol.startswith("BSE-"):
            raise ValueError("BSE logo required")
        r = requests.get(
            "https://images.dhan.co/symbol/" + quote(symbol, safe="") + ".png",
            timeout=10,
        )
        r.raise_for_status()
        data = r.content
    with Image.open(io.BytesIO(data)) as im:
        if (
            im.format != "PNG"
            or min(im.size) < 32
            or max(im.size) > 2048
            or not im.getbbox()
        ):
            raise ValueError("Missing logo")
    return "data:image/png;base64," + base64.b64encode(data).decode()


def draw(e, now, dest):
    esc = html.escape
    uri = logo(e["symbol"])
    img = (
        f'<img src="{uri}" style="width:170px;height:170px;padding:12px;object-fit:contain;background:white;border-radius:24px">'
        if uri
        else ""
    )
    size = 31 if sum(map(len, e["lines"])) > 295 else 38
    items = "".join(
        f'<div style="padding:18px 0;border-top:1px solid #366456">{esc(x)}</div>'
        for x in e["lines"]
    )
    body = f"""<div style="color:#f6dc93;font-size:32px;font-weight:700">{esc(e["tag"])}</div>
 <div style="display:flex;align-items:center;gap:36px">{img}<div style="font-weight:800;font-size:54px;line-height:1.2">{esc(e["name"])}</div></div>
 <div style="font-weight:800;color:#f6dc93;font-size:54px;line-height:1.45">{esc(e["metric"])}</div>
 <div style="font-size:{size}px;line-height:1.45;overflow-wrap:anywhere">{items}</div>"""
    doc = _shell(body, now.strftime("%d %b %Y • %H:%M IST"), e["source"], uri).replace(
        "Source:</strong>", "మూలం:</strong>"
    )
    if uri:
        with Image.open(io.BytesIO(base64.b64decode(uri.split(",")[1]))) as im:
            pixels = im.convert("RGBA").resize((48, 48)).getdata()
            color = max(
                (rgb[:3] for rgb in pixels if rgb[3] > 200),
                key=lambda x: max(x) - min(x),
                default=(45, 65, 95),
            )
            doc = (
                doc.replace("#104935", "rgb" + str(tuple(int(c * 0.42) for c in color)))
                .replace("#072219", "#101623")
                .replace("#04140e", "#060910")
            )
    return _render_html_to_png(doc, dest)


def caption(e, limit=500):
    suffix = f"\nమూలం • {e['source']}\n{e['url']}"
    main = f"{e['tag']}\n{e['name']} • {e['metric']}"
    english = next(
        (
            v
            for k, v in [
                ("రేపు", "Opens tomorrow"),
                ("ఈరోజు ప్రారంభం", "Opens today"),
                ("చివరి", "Closes today"),
                ("సబ్‌స్క్రిప్షన్", "Subscription update"),
                ("అమ్మకం", "Sale"),
                ("కొనుగోలు", "Purchase"),
                ("బిడ్డింగ్", "Bidding open"),
                ("హోల్డింగ్స్", "Portfolio changes"),
                ("మార్కెట్ ప్రారంభం", "Market open"),
                ("ముగింపు", "Market close"),
                ("ప్రీ మార్కెట్", "Pre-open"),
            ]
            if k in e["metric"] + " " + e["tag"]
        ),
        "Market update",
    )
    main += "\n" + english
    for line in e["lines"]:
        if len(main + line + suffix) + 1 > limit:
            break
        main += "\n" + line
    if len(main + suffix) > limit:
        main = e["name"] + " • " + e["metric"]
    if len(main + suffix) > limit:
        raise ValueError("Caption too long")
    return main + suffix


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def persist(path):
    git("add", "--", str(path))
    if git("diff", "--cached", "--name-only"):
        git("commit", "-m", "Update Stock Purse publication record", "--", str(path))
    git("push", "origin", "HEAD:main")
    return git("rev-parse", "HEAD")


def host(path):
    sha = persist(path)
    url = f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{sha}/{path}"
    for pause in [1, 3, 7, 15]:
        time.sleep(pause)
        r = requests.get(url, timeout=12)
        if r.ok and r.content == path.read_bytes():
            return url
    raise RuntimeError("PNG unavailable on GitHub")


def channels():
    result = {}
    for svc in ("x", "instagram", "threads"):
        if cfg.BUFFER_API_KEY:
            result[svc] = lambda url, cap, s=svc: publish_via_buffer(
                s, cap, url, getattr(cfg, "BUFFER_X_CHANNEL_ID", "") if s == "x" else ""
            )
    if cfg.META_ACCESS_TOKEN and cfg.IG_BUSINESS_ACCOUNT_ID:
        result["instagram"] = publish_to_instagram
    if cfg.THREADS_ACCESS_TOKEN and cfg.THREADS_USER_ID:
        result["threads"] = publish_to_threads
    if cfg.META_ACCESS_TOKEN and cfg.FB_PAGE_ID:
        result["facebook"] = publish_to_facebook_page
    return result


def fingerprint(e):
    return hashlib.sha256(e["key"].encode()).hexdigest()[:24]


def deliver(e, now, state, save):
    key = fingerprint(e)
    destinations = channels()
    pending = [s for s in destinations if s not in state.get(key, {})]
    if not pending and not cfg.DRY_RUN:
        if not destinations:
            raise RuntimeError("No publishing credentials")
        return
    path = Path("out" if cfg.DRY_RUN else "published") / (key + ".png")
    if not path.exists():
        frame = Path("assets/approved") / (key + ".png")
        clip = frame.with_suffix(".mp4")
        path.parent.mkdir(exist_ok=True)
        if frame.exists():
            with Image.open(frame) as im:
                im.verify()
            path.write_bytes(frame.read_bytes())
        elif clip.exists():
            subprocess.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-loglevel",
                    "error",
                    "-i",
                    str(clip),
                    "-frames:v",
                    "1",
                    str(path),
                ],
                check=True,
                timeout=20,
            )
        else:
            draw(e, now, path)
    if cfg.DRY_RUN:
        print("Preview", path, caption(e, 280))
        return
    url = host(path)
    failed = []
    for svc in pending:
        cap = caption(e, 280 if svc == "x" else 500)
        record = state.setdefault(key, {})
        record[svc] = "pending-review"
        save()
        try:
            res = destinations[svc](url, cap)
            if res.get("id") and str(res.get("status")).lower() not in (
                "failed",
                "error",
            ):
                record[svc] = "accepted"
            else:
                del record[svc]
                failed.append(svc)
        except Exception:
            failed.append(svc)
        save()
    if failed:
        raise RuntimeError("Unconfirmed: " + ",".join(failed))
