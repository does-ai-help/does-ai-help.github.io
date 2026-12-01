import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class LateNovemberTests(unittest.TestCase):
    def setUp(self):
        self.records = {r['id']: r for r in json.loads((ROOT / 'data/november-sources.json').read_text())}
        self.log = json.loads((ROOT / 'november/search-2026-11-30.json').read_text())
        self.additions = json.loads((ROOT / 'november/article-additions.json').read_text())

    def test_selected_sources_exist_and_have_reading_scopes(self):
        self.assertEqual(self.log['selected_count'], len(self.log['selected_ids']))
        for key in self.log['selected_ids']:
            source = self.records[key]
            self.assertEqual(source['verification']['checked_on'], '2026-11-30')
            self.assertTrue(source['limitations'])
            self.assertTrue(source['verification']['basis'])
            self.assertIn('related_to', source)

    def test_article_cites_all_selected_sources(self):
        article = '\n'.join(item['text'] for item in self.additions)
        cited = {key.strip().lstrip('@') for group in re.findall(r'\[@([^\]]+)\]', article) for key in group.split(';')}
        self.assertTrue(set(self.log['selected_ids']).issubset(cited))

    def test_reconstructions_are_not_independent_discoveries(self):
        for key in ['alpogerh2026', 'leanrhcertain2026', 'sernaugrh2026', 'adriazolarh2026']:
            self.assertEqual(self.records[key]['study_family'], 'alpoge-claude-rh-2026')
        self.assertIn('conditional', self.records['adriazolarh2026']['limitations'])

    def test_large_document_access_is_not_fabricated_chrome(self):
        for key in ['anthropicfable5card2026', 'anthropicfable52card2026']:
            self.assertEqual(self.records[key]['verification']['method'], 'public-publisher-pdf')
            self.assertNotIn('browser_verification', self.records[key])

    def test_month_end_metadata_and_deferral_expiry_are_distinct(self):
        config = json.loads((ROOT / 'november/preview.json').read_text())
        policy = json.loads((ROOT / 'releases/2026.11.0/access-deferrals.json').read_text())
        self.assertEqual(config['cutoff'], '2026-11-30')
        self.assertEqual(config['release_date'], '2026-11-30')
        self.assertEqual(policy['expires_on'], '2026-11-30')
        self.assertEqual(config['release_status'], 'draft-preview')


if __name__ == '__main__':
    unittest.main()
