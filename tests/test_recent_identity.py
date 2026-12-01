import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from verify_references import recent_identity_evidence


class RecentIdentityTests(unittest.TestCase):
    def setUp(self):
        self.now = dt.datetime(2026, 12, 1, 9, tzinfo=dt.timezone.utc)
        self.result = dict(id='x', url='https://example.org/article', expected_title='A real paper title',
                           checked_reference=True, identity_status='unresolved', conflicts=[],
                           observations=[{'access': {'status': 500}}])
        prior = {**self.result, 'identity_status': 'confirmed',
                 'observations': [{'access': {'status': 200, 'url': self.result['url']},
                                   'matched_title': self.result['expected_title']}]}
        self.audit = dict(checked_at='2026-11-30T21:00:00+00:00', complete=True,
                          blocking_ids=[], database_sha256='same-database', records=[prior])

    def evidence(self):
        return recent_identity_evidence(self.result, self.audit, 'same-database', self.now)

    def test_server_outage_retains_original_identity_timestamp(self):
        self.assertEqual(self.evidence()['checked_at'], self.audit['checked_at'])

    def test_not_found_denied_partial_or_unrelated_pages_cannot_use_cache(self):
        for code in [404, 410, 403, None, 200]:
            self.result['observations'] = [{'access': {'status': code}}]
            self.assertIsNone(self.evidence())
        self.result['observations'] = [{'access': {'status': 500}, 'titles': ['Another paper']}]
        self.assertIsNone(self.evidence())

    def test_stale_future_incomplete_or_different_database_cannot_pass(self):
        for key, value in [('checked_at', '2026-11-29T21:00:00+00:00'),
                           ('checked_at', '2026-12-02T09:00:00+00:00'),
                           ('complete', False), ('database_sha256', 'changed'), ('blocking_ids', ['x'])]:
            with self.subTest(key=key, value=value):
                audit = {**self.audit, key: value}
                self.assertIsNone(recent_identity_evidence(self.result, audit, 'same-database', self.now))

    def test_identity_conflicts_and_recursive_cache_are_rejected(self):
        for key, value in [('identity_status', 'mismatch'), ('conflicts', ['Wrong DOI'])]:
            result = {**self.result, key: value}
            self.assertIsNone(recent_identity_evidence(result, self.audit, 'same-database', self.now))
        self.audit['records'][0]['identity_status'] = 'recent-audit-confirmation'
        self.assertIsNone(self.evidence())

    def test_prior_identity_must_match_exact_current_record(self):
        self.audit['records'][0]['url'] = 'https://example.org/different'
        self.assertIsNone(self.evidence())
