import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from parsing.input_plan import plan_documents


class PlanTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.md = self.root / 'output' / 'markdowns'
        self.md.mkdir(parents=True)

    def test_skips_before_decoding_and_retries_empty_output(self):
        for name in ['b.PDF', 'a.jpg', 'c.txt']:
            (self.root / name).write_bytes(b'bad')
        (self.md / 'a.md').touch()
        (self.md / 'b.md').write_text('complete')
        report = plan_documents(self.root, self.md, True).summary()
        self.assertEqual(report['pending'], [str(self.root / 'a.jpg')])
        self.assertEqual(report['pending_bytes'], 3)
        self.assertEqual(len(report['skipped']), 1)
        self.assertEqual(len(report['ignored']), 1)
        self.assertEqual(len(plan_documents(self.root, self.md).pending), 2)

    def test_reject_duplicate_stems(self):
        for filename in ['page.jpg', 'page.pdf']:
            (self.root / filename).touch()
        with self.assertRaisesRegex(ValueError, 'page.md'):
            plan_documents(self.root, self.md)

    def test_no_model_or_site_packages_needed_for_plan_or_finished_run(self):
        source = self.root / 'done.pdf'
        source.touch()
        (self.md / 'done.md').write_text('ok')
        cli = Path(__file__).resolve().parents[1] / 'parsing/parse.py'
        cmd = [sys.executable, '-S', str(cli), '-i', str(source), '-o', str(self.md.parent), '--skip-processed']
        result = json.loads(subprocess.check_output(cmd + ['--plan']))
        self.assertEqual(result['skipped'], [str(source)])
        self.assertIn(b'No pending documents', subprocess.check_output(cmd))
