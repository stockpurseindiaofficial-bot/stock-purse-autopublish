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
from src.leads import monitor, match
from src.delivery import deliver, persist, cfg, channels


def year_review(n):
    yield dict(key='year-2026-nifty',tag="2026 • Year in Review",name="NIFTY 50",
               metric="ఏడాదిలో 3.14% డౌన్",
               lines=["చివరి సెషన్‌లో మాత్రం +0.92%", "డిసెంబర్ 31 క్లోజ్  25,309.90"],
               source="NSE • Indices",url="https://nsearchives.nseindia.in/content/indices/ind_close_all_31122026.csv",symbol=None)


def jobs(n, state):
    if n.date().isoformat()=="2027-01-01" and n.hour < 6:
        yield year_review, (n,)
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
        ("open", 555, 630),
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
        leads = monitor(now)
    except Exception as ex:
        print("::warning::Monitor unavailable", type(ex).__name__)
        leads = []
    for fn, args in jobs(now, state):
        try:
            events = fn(*args)
            if fn == filings:
                events = sorted(events, key=lambda e: not match(e, leads))
            for e in events:
                if fn == filings and match(e, leads):
                    print("News lead company matched to NSE", e["symbol"])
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
