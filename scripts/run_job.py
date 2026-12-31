import sys, json, os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.bulletins import (
    datetime,
    IST,
    filings,
    feeds,
    rss,
    ipo,
    market,
    deals,
)
from src.consensus import monthly
from src.leads import redbox, match
from src.delivery import deliver, persist, cfg, channels


def jobs(n, state):
    yield filings, (n,)
    for source in feeds:
        yield rss, (n, source)
    m = n.hour * 60 + n.minute
    if 1080 <= m < 1110:
        yield ipo, (n, "tomorrow", state)
    if 480 <= m < 510:
        yield monthly, (n,)
    if n.weekday() > 4:
        return
    if 495 <= m < 540:
        yield ipo, (n, "brief", state)
    if 510 <= m < 550:
        yield deals, (n,)
    if 600 <= m < 1080:
        yield ipo, (n, "hourly", state)
    for mode, start, end in [
        ("pre", 548, 555),
        ("open", 555, 580),
        ("close", 935, 965),
        ("flows", 1110, 1170),
    ]:
        if start <= m < end:
            yield market, (n, mode)


def main():
    now = datetime.now(IST)
    path = Path("state/dispatch.json")
    state = json.loads(path.read_text()) if path.exists() else {}

    def save():
        if not cfg.DRY_RUN:
            data = json.dumps(state, sort_keys=True, ensure_ascii=False, indent=2)
            if state and (not path.exists() or path.read_text() != data):
                path.write_text(data)
                persist(path)

    if not cfg.DRY_RUN and os.getenv("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Cloud only")
    print(now, "Channels:", list(channels()), "Preview:", cfg.DRY_RUN)
    if os.getenv("RECOVER_NEWS") == "true" and os.getenv("GITHUB_ACTIONS") == "true":
        from src.delivery import fingerprint
        from src.publishers.x_publisher import _buffer_graphql
        import time
        if len(channels()) != 4 or now.date().isoformat() != "2026-12-31":
            raise RuntimeError("Check date or channels")
        cfg.DRY_RUN = False
        for e in [*market(now,"open"), *filings(now)]:
            key = fingerprint(e)
            if key == "f6768df32f07a02e08b80b51":
                e.update(name="మార్కెట్ ఓపెనింగ్",metric="Open vs Previous Close")
            elif key == "4658761ba0431f60c69fcfa2":
                e["lines"]=["JK Maini Global Aerospace ద్వారా జర్మనీకి చెందిన Deharde GmbHపై 100% కంట్రోల్ తీసుకుంది. డిసెంబర్ 30న డీల్ పూర్తయింది."]
            else:
                continue
            deliver(e,now,state,save)
        time.sleep(15)
        for key in ("f6768df32f07a02e08b80b51","4658761ba0431f60c69fcfa2"):
            for svc,v in state.get(key,{}).items():
                if svc != "facebook" and v.startswith("accepted:"):
                    for args in ("input:{id:$id}", "id:$id"):
                        r=_buffer_graphql("query($id:PostId!){post("+args+"){status externalLink}}",{"id":v.split(":")[1]})
                        if r.get("data"):
                            print("Buffer check",key,svc,r["data"])
                            break
        return
    errors = 0
    if cfg.MAKE_FACEBOOK_WEBHOOK:
        print("Facebook routing via Make configured")
    elif cfg.FB_PAGE_TOKEN:
        from src.publishers.meta_publisher import verify_page
        try:
            verify_page()
            print("Verified Facebook Page: Stock Purse")
        except Exception:
            errors += 1
            print("::warning::Facebook Page verification failed")
    else:
        print("::warning::Facebook not enabled. Missing Make or Page credentials")
    if cfg.DRY_RUN and cfg.BUFFER_API_KEY:
        from src.publishers.x_publisher import _get_buffer_channels

        for ch in _get_buffer_channels():
            print(
                "Buffer check",
                ch["service"],
                "brand match",
                "stockpurse" in ch["name"].lower().replace(" ", ""),
                "X override match",
                ch["id"] == cfg.BUFFER_X_CHANNEL_ID,
            )
        if not _get_buffer_channels():
            print("::warning::Buffer channel lookup failed")
            errors += 1
    try:
        leads = redbox(now)
    except Exception as ex:
        print("::warning::Redbox unavailable", type(ex).__name__)
        leads = []
    for fn, args in jobs(now, state):
        try:
            events = fn(*args)
            if fn == filings:
                events = sorted(events, key=lambda e: not match(e, leads))
            for e in events:
                if fn == filings and match(e, leads):
                    print("Redbox company matched to NSE", e["symbol"])
                try:
                    deliver(e, now, state, save)
                except Exception as ex:
                    errors += 1
                    print("::warning::Held", e["name"], type(ex).__name__)
        except Exception as ex:
            errors += 1
            print("::warning::Source unavailable", fn.__name__, type(ex).__name__)
    save()
    if errors or not channels():
        sys.exit(1)


if __name__ == "__main__":
    main()
