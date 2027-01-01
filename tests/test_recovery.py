from datetime import datetime
from unittest import TestCase
from unittest.mock import patch, Mock
from src.delivery import deliver, fingerprint, cfg
from src.reviewed import reviewed


class Recovery(TestCase):
    @patch.object(cfg, "DRY_RUN", False)
    @patch.object(cfg, "BUFFER_API_KEY", "test")
    @patch("src.delivery.host", return_value="https://example.org/verified.png")
    @patch("src.delivery.publish_via_buffer")
    @patch("src.publishers.x_publisher._get_buffer_channels")
    def test_instagram_only(self, channels, send, host):
        now = datetime(2027, 1, 1, 12)
        e = next(reviewed(now))
        ch = dict(service="instagram", name="stockpurseindia", isDisconnected=True,
                  isLocked=False, isQueuePaused=False)
        channels.return_value = [ch]
        state = {}
        save = Mock()
        deliver(e, now, state, save)
        host.assert_not_called()
        ch["isDisconnected"] = False
        send.return_value = dict(id="a"*24, status="sending", via="buffer_free_api")
        deliver(e, now, state, save)
        deliver(e, now, state, save)
        self.assertEqual(send.call_count, 1)
        self.assertEqual(send.call_args.args[0], "instagram")
        self.assertEqual(list(state[fingerprint(e)]), ["instagram"])
        self.assertFalse(list(reviewed(datetime(2027, 1, 2))))
