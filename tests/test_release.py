import runpy
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
check_versions = runpy.run_path(str(ROOT / "scripts/check_release.py"))["check_versions"]


class ReleasePreflightTests(unittest.TestCase):
    def test_tag_must_match_the_distribution_version(self):
        with self.assertRaisesRegex(ValueError, "does not match"):
            check_versions(tag="v999.0.0")
        version = check_versions()
        self.assertEqual(check_versions(tag="v" + version), version)

    def test_inconsistent_package_version_or_download_url_blocks_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("pyproject.toml", "packaging/npm/package.json",
                         "packaging/nuget/Amark.csproj", "packaging/homebrew/amark.rb",
                         "gemini-extension.json"):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, root / name)
            formula = root / "packaging/homebrew/amark.rb"
            original = formula.read_text()
            version = check_versions(root)
            formula.write_text(original.replace('/download/v' + version, '/download/v999.0.0'))
            with self.assertRaisesRegex(ValueError, "download URLs"):
                check_versions(root)
            formula.write_text(original)
            extension = root / "gemini-extension.json"
            extension_original = extension.read_text()
            extension.write_text(extension_original.replace(version, "999.0.0"))
            with self.assertRaisesRegex(ValueError, "versions differ"):
                check_versions(root)
            extension.write_text(extension_original)
            formula.write_text(original.replace('version "' + version, 'version "999.0.0'))
            with self.assertRaisesRegex(ValueError, "versions differ"):
                check_versions(root)
