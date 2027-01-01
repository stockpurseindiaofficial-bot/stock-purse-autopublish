from unittest import TestCase
from unittest.mock import patch

from src.bulletins import IST, datetime, market
from src.mobile import card


class MarketMoves(TestCase):
    @patch("src.bulletins.get")
    def test_direction_against_previous_close(self, fetch):
        now = datetime(2026, 12, 31, 15, 40, tzinfo=IST)
        fetch.return_value = {
            "timestamp": "31-Dec-2026 15:40",
            "data": [
                dict(index=k, previousClose=25000, open=o, last=v)
                for k, o, v in [
                    ("NIFTY 50", 24985, 25000),
                    ("NIFTY BANK", 25010, 24980),
                    ("NIFTY MIDCAP 100", 25000, 25000),
                    ("INDIA VIX", 15, 15),
                ]
            ],
        }
        opening = next(market(now, "open"))
        closing = next(market(now, "close"))
        self.assertEqual(opening["moves"][0][3:], ("-15.00", "-0.06%"))
        for event, expected in [(opening, ["down", "up"]), (closing, ["flat", "down"])]:
            html = card(event, now, "")
            self.assertEqual([part.split('"')[0] for part in html.split('class="row ')[1:]], expected)
