from unittest import TestCase
from unittest.mock import patch
from src.publishers import meta_publisher as meta
from src import delivery

class Facebook(TestCase):
    def setUp(self):
        meta.verify_page.cache_clear()
        self.addCleanup(meta.verify_page.cache_clear)

    @patch.object(meta,'FB_PAGE_TOKEN','test')
    @patch.object(meta,'requests')
    def test_mismatch(self,http):
        http.get.return_value.json.return_value={'id':'other','name':'Stock Purse'}
        with self.assertRaises(RuntimeError):meta.publish_to_facebook_page('image','caption')
        http.post.assert_not_called()

    @patch.object(meta,'FB_PAGE_TOKEN','test')
    @patch.object(meta,'requests')
    def test_page(self,http):
        http.get.return_value.json.return_value={'id':meta.FB_PAGE_ID,'name':'Stock Purse'}
        http.post.return_value.status_code=200
        http.post.return_value.json.return_value={'id':'photo','post_id':'post'}
        self.assertEqual(meta.publish_to_facebook_page('image','caption')['id'],'post')
        self.assertTrue(http.post.call_args.args[0].endswith('/1489142650957075/photos'))

    @patch.object(delivery.cfg,'BUFFER_API_KEY','test')
    @patch.object(delivery.cfg,'FB_PAGE_TOKEN','test')
    def test_destinations(self):
        self.assertEqual(set(delivery.channels()),{'x','instagram','threads','facebook'})
