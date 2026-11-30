import http.client
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import verify_references as audit


class AuditTransportTests(unittest.TestCase):
    @patch('verify_references.urllib.request.urlopen')
    def test_partial_download_is_not_accepted_as_identity_evidence(self, opener):
        response = MagicMock()
        response.read.side_effect = http.client.IncompleteRead(b'untrusted partial content')
        opener.return_value.__enter__.return_value = response
        access, body = audit.retrieve_once('https://example.org/paper')
        self.assertEqual(body, b'')
        self.assertIsNone(access['status'])
        self.assertTrue(access['retryable'])
        self.assertIn('IncompleteRead', access['error'])
        self.assertNotIn('sha256', access)

    @patch('verify_references.time.sleep')
    @patch('verify_references.retrieve_once')
    def test_interrupted_response_can_recover(self, retrieve, sleep):
        retrieve.side_effect = [
            ({'status': None, 'retryable': True}, b''),
            ({'status': 200}, b'complete response'),
        ]
        self.assertEqual(audit.retrieve('https://example.org/paper'),
                         ({'status': 200}, b'complete response'))
        self.assertEqual(retrieve.call_count, 2)
        sleep.assert_called_once_with(3)

    @patch('verify_references.time.sleep')
    @patch('verify_references.retrieve_once')
    def test_repeated_interruptions_remain_unresolved_after_bounded_retries(self, retrieve, sleep):
        retrieve.return_value = ({'status': None, 'retryable': True}, b'')
        access, body = audit.retrieve('https://example.org/paper')
        self.assertEqual(retrieve.call_count, 3)
        self.assertEqual(sleep.call_count, 2)
        self.assertIsNone(access['status'])
        self.assertEqual(body, b'')
