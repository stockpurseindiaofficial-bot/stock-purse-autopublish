"""Time-limited, editor-verified releases keyed by the original filing URL."""

from src.bulletins import event


def reviewed(now):
    if "202701021450" <= now.strftime("%Y%m%d%H%M") < "202701022000":
        url = "https://admiralmarkets.com/analytics/traders-blog/brent-oil-price-31-december-2026"
        oil = event(
            url,
            "Iran • Before the new strikes",
            "Brent crude",
            "+7.13%",
            ["31 Dec close preceded the strikes", "No post-strike price on 2 Jan"],
            "Admirals • ICE Brent",
            url,
        )
        oil.update(
            visual="oil",
            chart=(84.32, 90.33, "30 Dec", "31 Dec", "March futures • USD/bbl"),
            strict=True,
            summary=(
                "డిసెం 31నే బ్రెంట్ $84.32 నుంచి $90.33కి పెరిగింది. కొత్త దాడుల తర్వాతి ధర ఇంకా రాలేదు.",
                "Brent +7.13% before the strikes. No new quote yet.",
            ),
        )
        yield oil
        url = "https://www.bseindia.com/xml-data/corpfiling/AttachLive/9feb9ed4-b84a-48a3-8e59-1d40baaa8fc8.pdf"
        order = event(
            url + "#details",
            "Odisha • Order details",
            "ARSS–CPM&A JV",
            "₹70.56 Cr",
            ["Two bridges over the Mahanadi", "Cuttack • 30 months • Excl. GST"],
            "BSE • ARSS",
            url,
            "ARSSINFRA",
        )
        order.update(
            visual="bridge",
            strict=True,
            summary=(
                "ARSS జేవీకి ఒడిశాలో రెండు బ్రిడ్జిల ఆర్డర్. విలువ ₹70.56 కోట్లు.",
                "ARSS–CPM&A JV • ₹70.56 Cr excl. GST • 30 months.",
            ),
        )
        yield order
        return
    if (
        now.strftime("%Y%m%d%H%M") < "202701011015"
        or now.strftime("%Y%m%d%H%M") >= "202701020000"
    ):
        return
    url = "https://nsearchives.nseindia.in/corporate/HMILNSE_01012027095127_SALESPRDEC26.pdf"
    item = event(
        url,
        "Auto sales • CY 2026",
        "Hyundai Motor India",
        "8,24,407 units",
        ["First time above 8 lakh", "Domestic 6,32,457  •  Exports 1,91,950"],
        "NSE • Hyundai India",
        url,
        "HYUNDAI",
    )
    item["summary"] = (
        "Hyundai India వార్షిక సేల్స్ తొలిసారి 8 లక్షలు దాటాయి.",
        "Hyundai India • CY 2026 sales hit a record 8,24,407 units (+8.7% YoY).",
    )
    item["growth"] = "+8.7% YoY"
    item["instagram_recovery"] = True
    yield item
