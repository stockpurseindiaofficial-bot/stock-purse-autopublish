from src.copy_text import caption as caption
import base64, hashlib, io, json, os, re, subprocess, time
from pathlib import Path
from urllib.parse import quote
import requests
from PIL import Image
from src.card_renderer import _render_html_to_png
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
    from src.mobile import card
    symbol = e.get("symbol")
    try:
        badge = logo(symbol)
    except Exception as exc:
        print("::warning::Primary logo unavailable", symbol, type(exc).__name__)
        badge = ""
        try:
            # Cross-reference a BSE code by exact, unique NSE legal name.
            if symbol and symbol.startswith("BSE-"):
                import csv
                response = requests.get("https://nsearchives.nseindia.in/content/equities/EQUITY_L.csv", timeout=5)
                response.raise_for_status()
                normalize = lambda s: " ".join(s.casefold().split())
                matches = {row["SYMBOL"] for row in csv.DictReader(response.text.splitlines(), skipinitialspace=True)
                           if normalize(row["NAME OF COMPANY"]) == normalize(e["name"])}
                if len(matches) == 1:
                    badge = logo(matches.pop())
            elif symbol and re.fullmatch("[A-Z0-9&_.-]{1,35}", symbol):
                response = requests.get("https://assets-netstorage.groww.in/stock-assets/logos2/"
                                        + quote(symbol, safe="") + ".png", timeout=5)
                response.raise_for_status()
                with Image.open(io.BytesIO(response.content)) as img:
                    if img.format == "PNG" and min(img.size) >= 32 and max(img.size) <= 2048 and img.getbbox():
                        img.load()
                        badge = "data:image/png;base64," + base64.b64encode(response.content).decode()
        except Exception as fallback:
            print("::warning::Logo fallback unavailable", type(fallback).__name__)
    if symbol and not badge:
        raise ValueError("Hold for verified company logo")
    return _render_html_to_png(card(e, now, badge), dest)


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
    if cfg.MAKE_FACEBOOK_WEBHOOK:
        from src.publishers.make_page import send
        result["facebook"]=send
    elif cfg.FB_PAGE_TOKEN:
        result["facebook"] = publish_to_facebook_page
    return result


def fingerprint(e):
    return hashlib.sha256(e["key"].encode()).hexdigest()[:24]


def instagram_ready():
    from src.publishers.x_publisher import _get_buffer_channels
    matches = [ch for ch in _get_buffer_channels()
               if ch.get("service") == "instagram" and
               (ch.get("name") or "").lower().lstrip("@") == "stockpurseindia"]
    return len(matches) == 1 and all(matches[0].get(flag) is False
                                     for flag in ("isDisconnected", "isLocked", "isQueuePaused"))


def deliver(e, now, state, save):
    if e.get("strict"):
        caption(e,280)
        caption(e,500)
    key = fingerprint(e)
    news = "News Update" in e.get("tag", "")
    if news and not cfg.DRY_RUN:
        issuer = re.sub(r"[^a-z0-9]", "", re.sub(r"(?i)\s+(limited|ltd\.?)$", "", e["name"]).lower())
        group = "news:" + issuer + ":" + e["metric"]
        previous = state.get(group, {})
        if previous.get("key") != key and now.timestamp() - previous.get("at", 0) < 5400:
            print("::warning::Similar company filing held", key)
            return
        if issuer == "baazarstyleretail" and now.strftime("%Y%m%d") == "20270102" and e["metric"] == "M&A Update":
            print("Already covered Baazar Style filing", key)
            return
    destinations = channels()
    if e.get("instagram_recovery") and not cfg.DRY_RUN:
        if "instagram" in state.get(key, {}):
            return
        if not cfg.BUFFER_API_KEY or not instagram_ready():
            print("Hyundai held until Instagram is connected in Buffer")
            return
        destinations = {"instagram": lambda url, cap: publish_via_buffer("instagram", cap, url)}
    if destinations.get("facebook") is publish_to_facebook_page:
        from src.publishers.meta_publisher import verify_page
        try:
            verify_page()
        except Exception:
            destinations.pop("facebook")
            print("::warning::Facebook Page authentication failed")
    pending = []
    retries = {}
    for svc in destinations:
        status = state.get(key, {}).get(svc, "")
        if not status:
            pending.append(svc)
        elif status.startswith("rejected:"):
            _, reason, count, stamp = status.split(":")
            if int(count) < 3 and now.timestamp() >= int(stamp) + 300 * int(count):
                pending.append(svc)
                retries[svc] = int(count)
            else:
                print("::warning::Delivery held", svc, reason, key)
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
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    image_key = "artwork:" + digest
    owner = state.get(image_key)
    if owner and owner != key:
        print("::warning::Duplicate artwork held", key, owner)
        return
    if not owner:
        for other in path.parent.glob("*.png"):
            if other != path and state.get(other.stem) and other.stat().st_size == path.stat().st_size:
                if hashlib.sha256(other.read_bytes()).hexdigest() == digest:
                    print("::warning::Previously dispatched artwork held", key, other.stem)
                    return
    url = host(path)
    state[image_key] = key
    if news:
        state[group] = {"key": key, "at": now.timestamp()}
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
                prefix = "accepted:"
                if res.get("via") == "buffer_free_api":
                    prefix = "sent:" if res.get("status") == "sent" else "processing:"
                record[svc] = prefix + str(res["id"])
                print("Accepted", svc, res["id"], res.get("status"))
            else:
                print(
                    "Rejected", svc, res.get("status"), res.get("id"), str(res.get("error") or res.get("skipped"))[:180]
                )
                # Only retry a known refusal. A timeout or incomplete response
                # could have created a post, so leave it pending for review.
                if not res.get("id") and (res.get("skipped") or res.get("refused")):
                    reason = res.get("reason", "unavailable")
                    count = retries.get(svc, 0) + 1
                    record[svc] = f"rejected:{reason}:{count}:{int(now.timestamp())}"
                    print("::error::Delivery rejected", svc, reason, key)
                elif res.get("id"):
                    record[svc] = "failed-review:" + str(res["id"])
                failed.append(svc)
        except Exception as exc:
            print("::error::Unconfirmed send", svc, key, type(exc).__name__, getattr(getattr(exc, "response", None), "status_code", ""))
            failed.append(svc)
        save()
    if failed:
        raise RuntimeError("Unconfirmed: " + ",".join(failed))


def reconcile_buffer(state, save):
    """Confirm asynchronous deliveries without duplicating outstanding requests."""
    from src.publishers.x_publisher import _buffer_graphql

    if cfg.DRY_RUN or not cfg.BUFFER_API_KEY:
        return
    for key, record in state.items():
        if not isinstance(record, dict):
            continue
        for svc in ("instagram", "threads", "x"):
            value = record.get(svc, "")
            if not isinstance(value, str) or not re.fullmatch("processing:[a-f0-9]{24}", value):
                continue
            post_id = value.split(":")[1]
            try:
                for args in ("input:{id:$id}", "id:$id"):
                    result = _buffer_graphql(
                        "query($id:PostId!){post("+args+"){status externalLink}}",
                        {"id":post_id},
                    )
                    post = (result.get("data") or {}).get("post")
                    if post:
                        break
                if not post:
                    print("::warning::Receipt unavailable", svc, key)
                    continue
                status = post.get("status")
                if status == "sent":
                    record[svc] = "sent:" + post_id
                    print("Published",svc,post.get("externalLink"))
                elif status in ("failed","error"):
                    record[svc] = "failed-review:" + post_id
                    print("::warning::Buffer delivery failed",svc,key)
                else:
                    print("Waiting for Buffer",svc,key)
            except Exception as exc:
                print("::warning::Receipt lookup failed",svc,type(exc).__name__)
    save()
