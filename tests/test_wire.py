from datetime import datetime, timedelta
from unittest import TestCase
from src.market_wire import pair_reports, report_id, price_event, IST
from src.evidence import extract_order, rbi_items
from src.copy_text import caption
from src.reviewed import reviewed
from src.mobile import card


class Wire(TestCase):
    now = datetime(2027, 1, 3, 12, tzinfo=IST)

    def test_syndication(self):
        a = (1, self.now, "https://www.bbc.com/a", "BBC", "Iran attacks Israel")
        b = (1, self.now, "https://news.sky.com/b", "Sky", "Iran strikes Israel")
        self.assertEqual(list(pair_reports([a, a], self.now)), [])
        e = next(pair_reports([a, b], self.now))
        self.assertIn(a[2], caption(e, 500))
        self.assertIn(b[2], caption(e, 280))
        self.assertIsNone(report_id("Iran may attack Israel"))
        self.assertIsNone(report_id("Iran attacks Israel?"))
        self.assertEqual(report_id(a[4]), report_id(b[4]))

    def test_headline_variants(self):
        self.assertEqual(
            report_id("US-Israeli strikes hit cities across Iran as casualties mount"),
            0,
        )
        self.assertEqual(
            report_id("Iran attacks Gulf nations in response to US-Israel strikes"), 2
        )
        self.assertIsNone(report_id("Iran warns it may attack Gulf states"))

    def test_price(self):
        ts = int(self.now.timestamp())
        m = dict(
            regularMarketTime=ts,
            previousClose=80,
            regularMarketPrice=84,
            symbol="BZ=F",
            currentTradingPeriod=dict(regular=dict(start=ts - 500, end=ts + 500)),
        )
        e = price_event("BZ=F", m, self.now)
        self.assertIn("+5.00%", caption(e, 280))
        self.assertIsNone(price_event("BZ=F", m, self.now + timedelta(days=1)))
        m["regularMarketPrice"] = 81
        self.assertIsNone(price_event("BZ=F", m, self.now))

    def test_order(self):
        self.assertEqual(extract_order("Award of Rs. 70,55,55,360.00"), "₹70.56 Cr")
        self.assertIsNone(extract_order("JV award of Rs. 10 crore"))
        self.assertIsNone(
            extract_order("Order for INR 20 crore. Contract INR 30 crore")
        )
        self.assertIsNone(extract_order("Receipt of letter of award"))

    def test_release(self):
        def row(day):
            return f'<div class="card"><span class="card__date">{day}</span><a class="card__title" href="/press-releases/policy-23">Policy</a></div>'

        self.assertEqual(
            len(list(rbi_items(row("03/01/2027") + row("January 03, 2027"), self.now))),
            1,
        )
        self.assertFalse(list(rbi_items(row("02/01/2027"), self.now)))

    def test_context(self):
        now = self.now.replace(day=2, hour=15)
        oil, weekend, bridge = list(reviewed(now))
        for e in (oil, weekend, bridge):
            self.assertLessEqual(len(caption(e, 280)), 280)
            self.assertNotIn("market.jpg", card(e, now, ""))
        self.assertIn("Dec 31 close", card(oil, now, ""))
        self.assertIn("IG weekend CFD", caption(weekend, 280))
        self.assertIn("JV", caption(bridge, 280))
