import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_references import access_deferral_valid


class PublicationDayExtensionTests(unittest.TestCase):
    def setUp(self):
        self.source = next(r for r in json.loads((ROOT / 'data/sources.json').read_text())
                           if r['id'] == 'baimehomework2026')
        self.decision = next(r for r in json.loads((ROOT / 'data/identity-exceptions.json').read_text())
                             if r['id'] == self.source['id'])
        self.release = json.loads((ROOT / 'data/release.json').read_text())
        self.result = {'identity_status': 'unresolved', 'conflicts': [], 'observations': []}

    def valid(self, day='2026-12-01'):
        return access_deferral_valid(self.decision, self.result, self.source, self.release, day)

    def test_explicit_renewal_is_valid_only_on_publication_day(self):
        self.assertTrue(self.valid())
        self.assertFalse(self.valid('2026-12-02'))
        self.assertFalse(self.valid('2026-11-30'))

    def test_cross_month_renewal_requires_explicit_extension(self):
        self.decision.pop('publication_day_extension')
        self.assertFalse(self.valid())

    def test_renewal_cannot_cover_another_monthly_edition_or_mismatch(self):
        self.release['release'] = '2026-12'
        self.assertFalse(self.valid())
        self.release['release'] = '2026-11'
        self.result['conflicts'] = ['Different source identity']
        self.assertFalse(self.valid())
