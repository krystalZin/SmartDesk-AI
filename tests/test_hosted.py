import io
import json
import unittest
from unittest.mock import patch
import hosted


def request(path, data=None):
    body = json.dumps(data).encode()
    env = dict(PATH_INFO=path, REQUEST_METHOD='GET' if data is None else 'POST',
               CONTENT_TYPE='application/json', CONTENT_LENGTH=str(len(body)))
    env['wsgi.input'] = io.BytesIO(body)
    status = []
    result = hosted.application(env, lambda code, headers: status.append(code))
    return status[0], b''.join(result).decode()


class PublicDemo(unittest.TestCase):
    def setUp(self):
        hosted.cache.clear()
        hosted.attempts.clear()

    def test_assets(self):
        html = request('/')[1]
        self.assertIn('Use IBM watsonx.ai', html)
        self.assertNotIn('No live IBM calls', html)
        js = request('/demo.js')[1]
        self.assertIn('await getGuidance(s,body.cloud)',js)
        self.assertIn("fetch('/api/config')",js)
        for path in ('/.env','/api/tickets','/data/smartdesk.db','/app.py'):
            self.assertEqual(request(path)[0],'404 Not Found')

    @patch('hosted.configured',return_value=True)
    @patch('hosted.recommend')
    def test_public_flow(self, recommend, config):
        def send(text):
            return request('/api/guidance',{'description':text})
        self.assertEqual(send('a'*251)[0],'400 Bad Request')
        self.assertTrue(json.loads(send('Suspicious email')[1])['requires_review'])
        self.assertTrue(json.loads(send('Cafeteria menu')[1])['requires_review'])
        recommend.assert_not_called()
        vpn = 'My VPN connection fails after a password change.'
        recommend.return_value = dict(hosted.triage(vpn),mode='IBM watsonx.ai (draft)')
        self.assertIn('watsonx.ai (draft)',send(vpn)[1])
        self.assertIn('cached example',send(vpn)[1])
        self.assertIn('limit reached',send('VPN failure')[1])
        recommend.assert_called_once_with(vpn,True)
        with patch('hosted.time.monotonic',return_value=hosted.attempts[0]+30):
            hosted.attempts[:] *= 6
            self.assertIn('limit reached',send('VPN failure')[1])
        self.assertEqual(set(hosted.cache),{vpn})
