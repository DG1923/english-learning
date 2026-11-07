import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_docs import validate

class ValidateDocsTests(unittest.TestCase):
    def test_pack_present(self):
        self.assertEqual(validate(), [])

    def test_missing_files_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            errors = validate(Path(tmp))
            self.assertTrue(any("Missing:" in x for x in errors))

    def test_broken_acceptance_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file = root / 'examples/VOICE-001/acceptance.example.md'
            file.parent.mkdir(parents=True)
            file.write_text('Only SC-01', encoding='utf-8')
            errors = validate(root)
            self.assertTrue(any('Missing acceptance scenario SC-02' in x for x in errors))

if __name__ == '__main__':
    unittest.main()
