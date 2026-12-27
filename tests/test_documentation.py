# SPDX-License-Identifier: MIT

import sys
from importlib.metadata import PathDistribution
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from piplicenses.cli import main
from tests import TESTS_PATH, CaptureOutput


class DocumentationTestCase(TestCase):
    def setUp(self) -> None:
        # Use the versions and metadata in the examples, not the developer's environment.
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        distributions = []
        for name, version, license_name, author, url, summary in (
            (
                "Django",
                "2.0.2",
                "BSD",
                "Django Software Foundation",
                "https://www.djangoproject.com/",
                "A high-level Python Web framework that encourages rapid development and clean, pragmatic design.",
            ),
            ("pytz", "2017.3", "MIT", "Stuart Bishop", "http://pythonhosted.org/pytz", "World timezone definitions, modern and historical"),
        ):
            path = Path(directory.name) / f"{name}-{version}.dist-info"
            path.mkdir()
            (path / "METADATA").write_text(
                f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\nLicense: {license_name}\n"
                f"Author: {author}\nHome-page: {url}\nSummary: {summary}\n",
                encoding="utf-8",
            )
            distributions.append(PathDistribution(path))

        discovery = mock.patch("piplicenses_lib.importlib_metadata.distributions", return_value=distributions)
        self.addCleanup(discovery.stop)
        discovery.start()

    def assert_example(self, document: str, *args: str) -> None:
        argv = ["pip-licenses", *args]
        prompt = f"(venv) $ {' '.join(argv)}\n"
        text = (TESTS_PATH.parent / document).read_text(encoding="utf-8")
        self.assertIn(prompt, text)
        expected, fence, _ = text.split(prompt, 1)[1].partition("```")
        self.assertTrue(fence)
        with mock.patch.object(sys, "argv", argv), CaptureOutput() as captured:
            main()
        self.assertEqual("", captured.stderr)
        # Ignore column padding, but preserve the order of the rows and their contents.
        self.assertEqual([line.split() for line in expected.rstrip().splitlines()], [line.split() for line in captured.stdout.rstrip().splitlines()])

    def test_readme(self) -> None:
        self.assert_example("README.md")

    def test_usage(self) -> None:
        for args in (
            ("--format=markdown",),
            ("--format=rst",),
            ("--format=confluence",),
            ("--format=html",),
            ("--format=csv",),
            ("--packages", "django"),
            ("--ignore-packages", "django"),
            ("--no-version",),
            ("--with-authors",),
            ("--with-urls",),
            ("--with-description",),
        ):
            with self.subTest(args=args):
                self.assert_example("USAGE.md", *args)
