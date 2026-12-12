import contextlib
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

from download_model import main


class DownloadTests(unittest.TestCase):
    def test_hub_accepts_only_current_arguments(self):
        calls = []

        def download(repo_id, *, local_dir):
            calls.append((repo_id, local_dir))

        hub = Mock(snapshot_download=download)
        with patch.dict(sys.modules, huggingface_hub=hub, modelscope=None):
            main(['--output-dir', 'cache'])
        name = 'MonkeyOCRv2-B-Parsing'
        self.assertEqual(calls, [('zenosai/' + name, str(Path('cache') / name))])

    def test_modelscope_revision(self):
        provider = Mock()
        with patch.dict(sys.modules, modelscope=provider, huggingface_hub=None):
            main(['-t', 'modelscope', '-n', 'small', '--output-dir', 'cache', '--revision', 'v1'])
        provider.snapshot_download.assert_called_once_with(
            'zenosai/small', local_dir=str(Path('cache') / 'small'), revision='v1'
        )

    def test_invalid_arguments_stop_before_import(self):
        for argv in (['-t', 'typo'], ['-n', '../outside'], ['-n', '']):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    main(argv)
                self.assertEqual(error.exception.code, 2)
