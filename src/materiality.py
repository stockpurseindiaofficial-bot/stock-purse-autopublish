"""Editorial gates. Never estimate revenue or infer a buyer from a letterhead."""

import os
import re
from decimal import Decimal


def order_reason(text, amount):
    value = Decimal(amount.strip("₹").split()[0].replace(",", ""))
    if re.search(
        r"(?i)\b(?:our|company's|its) (?:single )?largest(?: ever)? (?:single )?(?:order|contract)\b(?! book)",
        text,
    ):
        return "Company record"
    ratio = re.search(
        r"(?i)\b(?:this |the )?(?:order|contract)(?: value)? (?:represents|is equivalent to|constitutes) (\d+(?:\.\d+)?)% of (?:our |the company's )?(?:previous|last) (?:financial |fiscal )?year['’]s (?:annual )?(?:revenue|turnover)\b",
        text,
    )
    if ratio and Decimal(ratio[1]) >= Decimal(os.getenv("ORDER_REVENUE_PERCENT", "10")):
        return ratio[1] + "% of prior FY sales"
    buyer = re.search(
        r"(?i)\b(?:order|contract|loa|letter of award) (?:received |awarded )?(?:from|by) (?:the )?(NHAI|Indian Railways|Ministry of Defence|NTPC|Tata Power|L&T|Reliance Industries|ISRO|BHEL)\b",
        text,
    )
    if buyer:
        return "Buyer • " + buyer[1]
    if value >= Decimal(os.getenv("ORDER_MIN_CR", "100")):
        return "Large contract"


def corporate_topic(topic, text, investor):
    if topic == "New Order":
        return topic
    if re.search(
        r"(?i)\b(?:rumour|proposed|proposal|cancelled|not approved|denied|withdrawn|considering|may acquire|to consider)\b",
        text,
    ):
        return
    if re.search(
        r"(?i)\b(?:first[- ]in[- ]class|industry.first|world.s first)\b", text
    ) and re.search(
        r"(?i)\b(?:launched|patent granted|granted a patent|received approval)\b", text
    ):
        return "Innovation"
    if topic in ("Investor Filing", "Stake Update"):
        if not (investor or re.search(r"(?i)\bpromoters?\b", text)):
            return
        if not re.search(
            r"(?i)\b(?:purchased|acquired|invested|bought|increased|allotted)\b", text
        ):
            return
        if not re.search(
            r"(?i)\d(?:\.\d+)?\s*(?:%|(?:equity )?shares\b|crores?\b)", text
        ):
            return
    if topic == "Pharma Update" and not re.search(
        r"(?i)\b(?:final approval|approved|warning letter|import alert|recall)\b", text
    ):
        return
    if topic in ("M&A Update", "Corporate Action") and not re.search(
        r"(?i)\b(?:approved|completed|signed|effective)\b", text
    ):
        return
    return topic
