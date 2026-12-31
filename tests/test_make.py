from unittest import TestCase
from unittest.mock import patch
from src.delivery import channels,caption,cfg
from src.publishers.make_page import send

@patch.object(cfg,'MAKE_FACEBOOK_WEBHOOK','https://hook.eu1.make.com/example')
class MakeTest(TestCase):
    @patch.object(cfg,'BUFFER_API_KEY','test')
    @patch('src.publishers.make_page.requests.post')
    def test_routing(self,post):
        self.assertEqual(set(channels()),{'facebook','x','instagram','threads'})
        self.assertIs(channels()['facebook'],send)
        post.return_value.json.return_value={'page_id':cfg.FB_PAGE_ID,'post_id':'1234'}
        self.assertEqual(send('https://example.org/card.png','Sell')['id'],'1234')
        post.return_value.json.return_value={}
        with self.assertRaises(RuntimeError):send('https://example.org/card.png','Sell')
