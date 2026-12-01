import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class MonthlyPromotionTests(unittest.TestCase):
    def test_priorities_are_normalized_for_public_exports(self):
        records = json.loads((ROOT / 'data/sources.json').read_text())
        allowed = {'core', 'supporting', 'pending'}
        for record in records:
            self.assertIn(record['editorial_priority'], allowed, record['id'])

    def test_deployment_reuses_monthly_audit_without_live_publisher_checks(self):
        workflow = (ROOT / '.github/workflows/publish.yml').read_text()
        self.assertIn('--audit site/downloads/reference-verification.json', workflow)
        self.assertNotIn('scripts/verify_references.py', workflow)
        self.assertNotIn('scripts/check_links.py', workflow)
        monthly = (ROOT / '.github/workflows/monthly-check.yml').read_text()
        self.assertIn("cron: '0 8 1 * *'", monthly)
        self.assertIn('scripts/verify_references.py', monthly)

    def test_default_release_metadata(self):
        meta = json.loads((ROOT / 'data/release.json').read_text())
        self.assertEqual(meta['version'], '2026.11.1')
        self.assertEqual(meta['release_status'], 'final')
        self.assertEqual(meta['release_date'], '2026-12-01')
        self.assertEqual(meta['cutoff'], '2026-11-30')
        self.assertEqual(meta['canonical_url'], 'https://does-ai-help.github.io/')

    def test_final_manuscript_has_no_preview_status(self):
        article = (ROOT / 'manuscript/article.md').read_text()
        for phrase in ['November 2026 draft preview', 'provisional evidence cutoff', 'not the final November release']:
            self.assertNotIn(phrase, article)
        self.assertIn('four contextual', article.lower())
        self.assertIn('## November release: what changes', article)

    def test_october_pdf_is_preserved(self):
        archived = ROOT / 'site/editions/2026-10/downloads/does-ai-help-2026.10.15.pdf'
        original = ROOT / 'releases/2026-10.15/does-ai-help-2026.10.15.pdf'
        self.assertEqual(archived.read_bytes(), original.read_bytes())
        self.assertIn('editions/2026-10/', (ROOT / 'site/releases.html').read_text())

    def test_preview_publisher_cannot_overwrite_monthly_release(self):
        workflow = (ROOT / '.github/workflows/november-preview.yml').read_text()
        self.assertIn('if: ${{ false }}', workflow)
        self.assertNotIn('  push:', workflow)
        self.assertIn("github.ref == 'refs/heads/main'", (ROOT / '.github/workflows/publish.yml').read_text())

    def test_current_unverified_flags_survive_promotion(self):
        page = (ROOT / 'site/bibliography.html').read_text()
        decisions = json.loads((ROOT / 'november/access-deferrals.json').read_text())
        self.assertEqual(len(decisions['records']), 4)
        self.assertEqual(decisions['expires_on'], '2026-12-01')
        self.assertTrue(decisions['publication_day_extension'])
        self.assertGreaterEqual(page.count('Currently unverified for November'), 4)
        self.assertTrue((ROOT / 'site/downloads/does-ai-help-access-deferrals-2026.11.1.json').exists())

    def test_final_pdf_metadata_and_affiliation(self):
        from pypdf import PdfReader
        pdf = PdfReader(ROOT / 'site/downloads/does-ai-help-2026.11.1.pdf')
        first = pdf.pages[0].extract_text()
        self.assertIn('November 2026', first)
        self.assertNotIn('draft preview', first.lower())
        self.assertIn('Jit Team', first)


if __name__ == '__main__':
    unittest.main()
