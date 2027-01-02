from unittest import TestCase
from datetime import datetime
from src.delivery import caption
from src.copy_text import TEL
from src.mobile import card


class CopyTests(TestCase):
    def test_all_formats(self):
        for tag, metric, lines in [
            (
                "Market Close",
                "vs Previous Close",
                ["NIFTY 50 25,001 +1 pts (+0.01%)", "NIFTY BANK 50,000 0 pts (0%)"],
            ),
            (
                "IPO Morning Brief",
                "ఈరోజే Last Day",
                ["Day 1 • 16:00 వరకు Subscription 3×"],
            ),
            ("రేపటి IPO", "రేపు Open అవుతోంది", []),
            ("IPO Update", "2.33× Subscription", ["Shares Bid 130"]),
            ("Bulk Deal • 30 Dec", "Sell • ₹10 Cr", ["ABC Fund"]),
            (
                "Dec 2026 • AMC Tracker",
                "Stake Reduced",
                ["One • 13 AMCs", "Share count ఆధారంగా • Tiesలో కొన్ని మాత్రమే"],
            ),
            ("NSE • News Update", "M&A Update", ["Example Limited announced a proposed acquisition of shares in ABC."]),
            ("Provisional Data", "Net Flows", ["FII ₹-3.12 Cr"]),
        ]:
            with self.subTest(tag=tag):
                e = dict(
                    tag=tag,
                    name="Example Limited",
                    symbol="EXAMPLE",
                    metric=metric,
                    lines=lines,
                    source="NSE",
                    url="https://www.nseindia.com/" + "a" * 65,
                    moves=[
                        ("NIFTY 50", "25,001", 1, "+1", "+0.01%"),
                        ("NIFTY BANK", "50,000", 0, "0", "0%"),
                    ],
                )
                if tag != "Market Close":
                    del e["moves"]
                self.assertNotRegex(card(e, datetime.now(), ""), TEL)
                for limit in (280, 500):
                    text = caption(e, limit)
                    te, en, source = text.split("\n\n")
                    self.assertRegex(te, TEL)
                    self.assertNotRegex(en, TEL)
                    self.assertIn("Source • NSE", source)
                    self.assertTrue(source.endswith(e["url"]))
                    self.assertLessEqual(len(text), limit)

    def test_hold_empty_filing(self):
        e = dict(tag="NSE • News Update", name="Example Limited", metric="M&A Update",
                 lines=["Acquisition of shares. " * 18], source="NSE")
        with self.assertRaisesRegex(ValueError, "Hold for a verified"):
            card(e, datetime.now(), "")

    def test_vote_is_not_completion(self):
        e = dict(
            tag="NSE • News Update",
            name="Example Limited",
            metric="M&A Update",
            lines=[
                "Example confirms that shareholders of ABC Ltd approved the Merger Agreement at the AGM. Closing is conditional."
            ],
            source="NSE",
            url="https://www.nseindia.com/",
        )
        html = card(e, datetime.now(), "")
        self.assertIn("ABC Ltd shareholders voted in favour", html)
        self.assertNotIn("completed", html)
        self.assertIn("ABC Ltd షేర్‌హోల్డర్లు", caption(e, 280))
        e["lines"] = [
            "ABC has not completed the acquisition of 100% control of XYZ, as previously announced."
        ]
        self.assertNotIn("Acquisition completed", card(e, datetime.now(), ""))

    def test_ipo_time_and_deal(self):
        e = dict(
            tag="IPO Update",
            name="Example",
            metric="3× Subscription",
            lines=["Shares Bid 300", "Shares Offered 100", "12:30 IST NSE Update"],
            source="NSE",
            url="https://www.nseindia.com/",
        )
        self.assertIn("Checked 12:30 IST", card(e, datetime.now(), ""))
        self.assertIn("12:30 IST", caption(e, 280))
        e.update(
            tag="Bulk Deal • 31 Dec", metric="Sell • ₹12 Cr", lines=["Example Fund"]
        )
        self.assertIn("Sold <b>₹12 Cr", card(e, datetime.now(), ""))
