from unittest import TestCase
from unittest.mock import Mock, patch
from src.delivery import cfg, reconcile_buffer


class ReceiptTests(TestCase):
    @patch.object(cfg, 'BUFFER_API_KEY', 'test')
    @patch.object(cfg, 'DRY_RUN', False)
    @patch('src.publishers.x_publisher._buffer_graphql')
    def test_confirm_only(self, api):
        ident = "a" * 24
        data = {"story":{"instagram":"processing:"+ident}}
        for status in ("sending","sent"):
            api.return_value = {"data":{"post":{"status":status}}}
            reconcile_buffer(data, Mock())
            self.assertEqual(data["story"]["instagram"], ("sent:" if status=="sent" else "processing:")+ident)
        reconcile_buffer(data, Mock())
        self.assertEqual(api.call_count,2)
