"""Time-limited, editor-verified releases keyed by the original filing URL."""

from src.bulletins import event


def reviewed(now):
    if "202701021450" <= now.strftime("%Y%m%d%H%M") < "202701022000":
        url = "https://admiralmarkets.com/analytics/traders-blog/brent-oil-price-31-december-2026"
        oil = event(
            url + "#photo-v2",
            "Iran • Before the new strikes",
            "Brent crude",
            "+7.13%",
            ["31 Dec close preceded the strikes", "Brent futures • Dec 31 close"],
            "Admirals • ICE Brent",
            url,
        )
        oil.update(
            visual="oil",
            chart=(84.32, 90.33, "30 Dec", "31 Dec", "March futures • USD/bbl"),
            strict=True,
            summary=(
                "ఇరాన్‌పై కొత్త దాడులకు ముందే బ్రెంట్ $84.32 నుంచి $90.33కి పెరిగింది.",
                "Brent +7.13% on Dec 31. Before the strikes.",
            ),
        )
        yield oil
        url = "https://www.moneycontrol.com/news/business/if-oil-markets-are-closed-how-did-us-crude-jump-nearly-8-on-saturday-after-iran-strikes-14115267.html"
        weekend = event(
            url, "Iran strikes • 2 Jan", "US crude", "Nearly +8%",
            ["IG weekend CFD • Not Brent", "Not an exchange settlement"],
            "Moneycontrol", url,
        )
        weekend.update(visual="oil", strict=True, summary=(
            "దాడుల తర్వాత IGలో US క్రూడ్ దాదాపు 8% పెరిగింది.",
            "IG weekend CFD, not Brent close.",
        ))
        yield weekend
        url = "https://www.bseindia.com/xml-data/corpfiling/AttachLive/9feb9ed4-b84a-48a3-8e59-1d40baaa8fc8.pdf"
        order = event(
            url + "#details-photo-v2",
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
                "మహానదిపై రెండు బ్రిడ్జిలకు ARSS జేవీకి ₹70.56 కోట్ల ఆర్డర్.",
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
