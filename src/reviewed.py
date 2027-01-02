"""Time-limited, editor-verified releases keyed by the original filing URL."""

from src.bulletins import event


def reviewed(now):
    if "202701021430" <= now.strftime("%Y%m%d%H%M") < "202701021830":
        url = "https://apnews.com/article/d9b59bdb470d0c2389b49999b4b51876"
        item = event(
            url, "Global markets • West Asia", "US and Israel strike Iran",
            "Watch crude oil",
            ["India watch • Oil import costs and USD/INR"],
            "Associated Press", url,
        )
        item["summary"] = (
            "ఇరాన్‌పై అమెరికా, ఇజ్రాయెల్ మళ్లీ దాడులు చేశాయి. భారత్‌కి క్రూడ్ ధరలు కీలకం.",
            "US and Israel strike Iran again. Watch crude oil and USD/INR.",
        )
        yield item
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
