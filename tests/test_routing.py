import os
import unittest
from unittest.mock import patch
from engine import recommend

@patch.dict(os.environ, WATSONX_API_KEY='fake', WATSONX_PROJECT_ID='test',
            WATSONX_MODEL_ID='test', WATSONX_URL='https://example.invalid')
@patch('engine.post')
class RoutingTests(unittest.TestCase):
    def test_bypass(self, post):
        for message in ('Malicious email', 'Account compromised', 'Critical outage'):
            result = recommend(message, True)
            self.assertEqual(result['priority'], 'High')
            self.assertTrue(result['requires_review'])
        self.assertIsNone(recommend('Update parking reservation', True)['source'])
        post.assert_not_called()

    def test_draft(self, post):
        post.side_effect = [{'access_token':'fake'}, {'choices':[{'message':{'content':'Draft'}}]}]
        result = recommend('VPN trouble', True)
        self.assertEqual(result['recommendation'], 'Draft')
        self.assertEqual(result['source'], 'KB-101')
        self.assertIn('KB-101', post.call_args.args[1].decode())

    def test_fallback(self, post):
        post.side_effect = TimeoutError()
        with self.assertLogs(level='WARNING'):
            result = recommend('VPN trouble', True)
        self.assertIn('cloud unavailable', result['mode'])
        self.assertEqual(result['recommendation'], recommend('VPN trouble')['recommendation'])
