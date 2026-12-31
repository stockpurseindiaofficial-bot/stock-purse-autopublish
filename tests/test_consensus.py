from unittest import TestCase
from src.consensus import rankings


class Consensus(TestCase):
    def test_all(self):
        rows = []
        for amc in ["A", "B"]:
            for cap in ["Large Cap", "Mid Cap", "Small Cap"]:
                for i, (x, y) in enumerate([(0, 2), (1, 2), (1, 0), (2, 1)]):
                    for m, v in enumerate([x, y]):
                        for scheme in ["a", "b"]:
                            if v:
                                rows.append(
                                    dict(
                                        month=m,
                                        amc=amc,
                                        isin="INE" + cap[0] + str(i).zfill(8),
                                        cap=cap,
                                        name=str(i),
                                        shares=v,
                                    )
                                )
        scores, houses = rankings(rows, [0, 1])
        self.assertEqual(len(scores), 12)
        for (cap, i), counts in scores.items():
            self.assertEqual(counts, {str(i): 2})
