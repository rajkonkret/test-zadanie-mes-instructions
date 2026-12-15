import hashlib
import tempfile
import unittest
from pathlib import Path
from scripts.verify_release import LEVELS, verify


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / 'report.txt'
        self.path.write_bytes(b'synthetic test fixture, not real evidence')
        self.artifact = 'sha256:' + 'a' * 64
        self.data = {'level': 2, 'policy_version': '1.0', 'artifact': self.artifact,
                     'scope': 'synthetic fixture', 'gates': {}}
        for gate in LEVELS[1] | LEVELS[2]:
            self.data['gates'][gate] = {'status': 'pass', 'owner': 'Author', 'reviewer': 'Reviewer',
                'evidence': [{'path': 'report.txt', 'sha256': 'sha256:' + hashlib.sha256(self.path.read_bytes()).hexdigest()}]}

    def check(self):
        return verify(self.data, self.root, 2, self.artifact)

    def test_complete_structure(self):
        self.assertEqual(self.check(), [])

    def test_missing_gate(self):
        del self.data['gates']['recovery']
        self.assertTrue(self.check())

    def test_changed_evidence(self):
        self.path.write_text('tampered')
        self.assertTrue(self.check())

    def test_wrong_artifact(self):
        self.data['artifact'] = 'sha256:' + 'b' * 64
        self.assertTrue(self.check())

    def test_downgrade(self):
        self.data['level'] = 1
        self.assertTrue(self.check())

    def test_self_review(self):
        self.data['gates']['review']['reviewer'] = ' author '
        self.assertTrue(self.check())

    def test_unauthorized_exception(self):
        self.data['gates']['recovery']['status'] = 'exception'
        self.assertTrue(self.check())

    def test_expired_exception(self):
        self.data['gates']['code_quality'].update(status='exception', expires='2000-01-01T00:00:00+00:00', rationale='test', compensating_controls='test', remediation='test')
        self.assertTrue(self.check())

    def test_na_without_rationale(self):
        self.data['gates']['accessibility']['status'] = 'not_applicable'
        self.assertTrue(self.check())

    def test_outside_root(self):
        self.data['gates']['review']['evidence'][0]['path'] = '../outside.txt'
        self.assertTrue(self.check())

    def test_unknown_status(self):
        self.data['gates']['review']['status'] = 'not_run'
        self.assertTrue(self.check())
