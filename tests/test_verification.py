import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from verify_references import check, doi_normal, exception_valid, page_metadata, title_match


class IdentityTests(unittest.TestCase):
    @patch("verify_references.registry_metadata")
    @patch("verify_references.retrieve")
    def test_challenge_page_requires_authoritative_identity_not_http_success(self, fetch, registry):
        fetch.return_value = ({"status": 200, "url": "https://example.org"}, b"<title>Client Challenge</title>")
        registry.return_value = [{"access": {"url": "https://api.crossref.org/works/test"}, "titles": ["Generative AI at Work"], "doi": "10.1234/right"}]
        self.assertEqual(check({"id": "x", "title": "Generative AI at Work", "url": "https://example.org", "doi": "10.1234/right"})["identity_status"], "confirmed")
        registry.return_value = []
        self.assertEqual(check({"id": "x", "title": "Generative AI at Work", "url": "https://example.org", "doi": "10.1234/right"})["identity_status"], "unresolved")

    def test_punctuation_and_site_suffix(self):
        self.assertTrue(title_match("Does AI Help?", "Does AI Help? | A Research Review")[0])

    def test_unrelated_or_generic_title(self):
        for title in ["Nature", "Concentraties in het bankwezen", "Page not found", "Just a moment"]:
            self.assertFalse(title_match("Generative AI at Work", title)[0])

    def test_topic_similarity_is_not_identity(self):
        self.assertFalse(title_match("Generative AI at Work", "Generative AI in Education")[0])

    def test_metadata_priority_and_doi(self):
        m = page_metadata(b'<title>Site</title><meta name="citation_title" content="Generative AI at Work"><meta name="citation_doi" content="10.1093/qje/qjae044">')
        self.assertIn("Generative AI at Work", m["titles"])
        self.assertEqual(doi_normal("https://doi.org/10.1093/QJE/QJAE044"), m["doi"])

    def test_svg_titles_do_not_concatenate_document_title(self):
        m = page_metadata(b"<title>Study title</title><svg><title>Icon</title></svg>")
        self.assertEqual(m["titles"], ["Study title", "Icon"])

    @patch("verify_references.registry_metadata")
    @patch("verify_references.retrieve")
    def test_registry_match_cannot_hide_wrong_source_url(self, fetch, registry):
        fetch.return_value = ({"status": 200, "url": "https://example.org"}, b"<title>A completely unrelated research study</title>")
        registry.return_value = [{"access": {"url": "https://api.crossref.org/works/test"}, "titles": ["Generative AI at Work"], "doi": "10.1234/right"}]
        result = check({"id": "x", "title": "Generative AI at Work", "url": "https://example.org", "doi": "10.1234/right"})
        self.assertEqual(result["identity_status"], "unresolved")

    @patch("verify_references.retrieve")
    def test_http_success_not_identity(self, fetch):
        fetch.return_value = ({"status": 200, "url": "https://example.org"}, b"<title>Unrelated work</title>")
        result = check({"id": "x", "title": "Generative AI at Work", "url": "https://example.org"})
        self.assertEqual(result["identity_status"], "unresolved")

    @patch("verify_references.retrieve")
    def test_matching_title_with_wrong_authors_needs_review(self, fetch):
        fetch.return_value = ({"status": 200, "url": "https://example.org"}, b'<title>Generative AI at Work</title><meta name="citation_author" content="Different, Person">')
        result = check({"id": "x", "title": "Generative AI at Work", "url": "https://example.org", "authors": ["Smith, Alice"]})
        self.assertEqual(result["identity_status"], "unresolved")

    @patch("verify_references.registry_metadata")
    @patch("verify_references.retrieve")
    def test_doi_conflict_blocks_even_matching_title(self, fetch, registry):
        fetch.return_value = ({"status": 200, "url": "https://example.org"}, b'<title>Generative AI at Work</title><meta name="citation_doi" content="10.1234/wrong">')
        registry.return_value = []
        result = check({"id": "x", "title": "Generative AI at Work", "url": "https://example.org", "doi": "10.1234/right"})
        self.assertEqual(result["identity_status"], "mismatch")

    def test_expired_or_mismatch_exception_rejected(self):
        result = {"identity_status": "unresolved", "expected_title": "Generative AI at Work", "url": "https://example.org"}
        ex = {"reviewer": "Editor", "reason": "Primary metadata inspected", "evidence_url": "https://example.org", "observed_title": result["expected_title"], "expected_title": result["expected_title"], "url": result["url"], "checked_on": "2026-10-13", "expires_on": "2026-11-13"}
        self.assertTrue(exception_valid(ex, result, "2026-10-13"))
        self.assertFalse(exception_valid(ex, result, "2026-12-13"))
        result["identity_status"] = "mismatch"
        self.assertFalse(exception_valid(ex, result, "2026-10-13"))

    def test_official_markdown_heading_is_inspectable(self):
        self.assertEqual(page_metadata(b'# Contributing to Redox\n\nPolicy text')['titles'], ['Contributing to Redox'])

    @patch('verify_references.registry_metadata', return_value=[])
    @patch('verify_references.retrieve')
    def test_arxiv_related_journal_doi_is_not_a_preprint_identity_conflict(self, fetch, registry):
        url = 'https://arxiv.org/abs/2610.38647'
        fetch.return_value = ({'url': url, 'status': 200, 'resolved_url': url}, b'<title>A research paper title</title><meta name="citation_doi" content="10.1177/journal-version">')
        record = {'id': 'x', 'title': 'A research paper title', 'url': url, 'arxiv_id': '2610.38647v1', 'doi': '10.48550/arXiv.2610.38647'}
        self.assertEqual(check(record)['identity_status'], 'confirmed')
        record['doi'] = '10.48550/arXiv.9999.00001'
        self.assertEqual(check(record)['identity_status'], 'mismatch')

    @patch('verify_references.page_metadata')
    @patch('verify_references.retrieve')
    def test_pdf_opening_anchor_is_explicit_and_content_bound(self, fetch, metadata):
        url = 'https://example.org/note.pdf'
        anchor = 'A distinctive inspected opening sentence that is long enough to identify this otherwise untitled public research note.'
        fetch.return_value = ({'url': url, 'status': 200, 'resolved_url': url}, b'%PDF')
        metadata.return_value = {'titles': [''], 'pdf_identity_text': anchor}
        record = {'id': 'x', 'title': 'An untitled research announcement', 'url': url, 'pdf_identity_anchors': [anchor]}
        result = check(record)
        self.assertEqual(result['identity_status'], 'confirmed')
        self.assertEqual(result['observations'][0]['identity_basis'], 'Inspected PDF opening-text anchors')
        record['pdf_identity_anchors'] = ['short']
        self.assertEqual(check(record)['identity_status'], 'unresolved')
        record['pdf_identity_anchors'] = [anchor + ' not actually present']
        self.assertEqual(check(record)['identity_status'], 'unresolved')


if __name__ == "__main__":
    unittest.main()
