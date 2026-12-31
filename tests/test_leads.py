from datetime import datetime, timedelta, timezone
from unittest import TestCase
from unittest.mock import patch

from src.leads import match, monitor


class LeadTests(TestCase):
    def test_freshness_and_isolation(self):
        now = datetime.now(timezone.utc)

        def sample(url):
            if 'moneycontrol' in url:
                raise ValueError('offline')
            return [(now, 'Raymond: news'), (now - timedelta(minutes=91), 'stale'),
                    (now + timedelta(minutes=1), 'future')]

        with patch("src.leads.read_feed", side_effect=sample):
            self.assertEqual(monitor(now), ["RAYMOND: NEWS"])

    def test_company_word_boundary(self):
        e = dict(name="Raymond Limited", symbol="RAYMOND")
        self.assertTrue(match(e, ["MARKETS: RAYMOND ACQUISITION"]))
        self.assertFalse(match(e, ["RAYMONDS"]))
