import unittest
from src.materiality import order_reason, corporate_topic


class Editorial(unittest.TestCase):
    def test_order(self):
        small = "₹3.96 Cr"
        self.assertIsNone(
            order_reason("order from domestic entity. NTPC supplier", small)
        )
        self.assertTrue(order_reason("Order from NHAI", small))
        self.assertTrue(order_reason("our largest ever order", small))
        self.assertTrue(
            order_reason("order represents 11% of our previous year's revenue", small)
        )
        self.assertIsNone(order_reason("margin 12% of revenue", small))
        self.assertTrue(order_reason("contract", "₹100.00 Cr"))

    def test_deal(self):
        for s in (
            "promoter meeting",
            "promoter acquired shares",
            "promoter proposed to buy 11%",
        ):
            self.assertIsNone(corporate_topic("Stake Update", s, None))
        self.assertTrue(corporate_topic("Stake Update", "promoter acquired 8%", None))
        self.assertTrue(corporate_topic(None, "launched industry-first chip", None))
