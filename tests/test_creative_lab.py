import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from PIL import Image
from creative_lab import run

class FrozenAnanasTests(unittest.TestCase):
    def test_demo_entries_do_not_count(self):
        entry={'works':[{'status':'published','demo':True,'published_at':datetime.now(timezone.utc).isoformat()}]}
        self.assertEqual(run.count_today(entry),0)
    def test_real_entry_counts(self):
        entry={'works':[{'status':'published','demo':False,'published_at':datetime.now(timezone.utc).isoformat()}]}
        self.assertEqual(run.count_today(entry),1)
    def test_fingerprint_stable(self):
        im=Image.new('RGB',(100,100),'red')
        self.assertEqual(run.fingerprint(im),run.fingerprint(im.copy()))
    def test_dry_run_avoids_api(self):
        with patch.object(run,'MODE','dry-run'),patch.object(run,'api',side_effect=AssertionError('Paid request')):
            run.main()

if __name__ == '__main__':
    unittest.main()
