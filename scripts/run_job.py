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
    monthly,
)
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
    errors = 0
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
    if os.getenv("LIVE_CHECK")=="true" and not cfg.DRY_RUN:
        from src.delivery import fingerprint
        from src.publishers.x_publisher import _buffer_graphql,_get_buffer_channels
        import time
        for ch in _get_buffer_channels():
            if "stockpurse" in ch["name"].lower().replace(" ",""):
                print("Brand",ch["service"],ch["name"])
        e=next(x for x in deals(now) if x["symbol"]=="DIVISLAB" and "MORGAN STANLEY" in x["key"] and "30 Dec" in x["tag"])
        try: deliver(e,now,state,save)
        finally:
            for svc,v in state.get(fingerprint(e),{}).items():
                if not v.startswith("accepted:"):continue
                for param in ("input:{id:$id}","id:$id"):
                    data=_buffer_graphql("query($id:PostId!){post("+param+"){status externalLink}}",{"id":v.split(":")[1]})
                    if data.get("data",{}).get("post"):
                        print("Delivery",svc,data["data"]["post"])
                        break
                    print(str(data.get("errors"))[:180])
        return
    for fn, args in jobs(now, state):
        try:
            for e in fn(*args):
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
