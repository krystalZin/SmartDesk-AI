import unittest, tempfile
from pathlib import Path
import app
from engine import triage, recommend
class EngineTests(unittest.TestCase):
    def test_vpn(self): self.assertEqual(triage('VPN connection fails after password change')['category'],'Network')
    def test_phishing(self):
        r=triage('Suspicious phishing email'); self.assertEqual(r['priority'],'High'); self.assertTrue(r['requires_review'])
    def test_unknown(self): self.assertIsNone(triage('Cafeteria menu')['source'])
    def test_offline(self): self.assertEqual(recommend('Password reset')['mode'],'Local retrieval')
class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=app.DB; app.DB=Path(self.tmp.name)/'test.db'; app.init()
    def tearDown(self): app.DB=self.old; self.tmp.cleanup()
    def test_seed_once(self): app.init(); self.assertEqual(len(app.list_tickets()),120)
    def test_create_and_resolve(self):
        t=app.create_ticket('VPN connection fails'); self.assertEqual(t['status'],'Open'); self.assertEqual(t['sample'],0)
        t=app.update_ticket(t['id'],'Resolved','Self-service'); self.assertEqual(t['resolution'],'Self-service'); self.assertTrue(t['resolved'])
        t=app.update_ticket(t['id'],'Open'); self.assertIsNone(t['resolved'])
    def test_escalated(self):
        t=app.create_ticket('Suspicious phishing email'); self.assertEqual(t['status'],'Escalated')
        with self.assertRaises(ValueError): app.update_ticket(t['id'],'Resolved','Self-service')
    def test_invalid(self):
        with self.assertRaises(ValueError): app.create_ticket('x')
        with self.assertRaises(ValueError): app.update_ticket(1,'arbitrary')
if __name__=='__main__': unittest.main()
