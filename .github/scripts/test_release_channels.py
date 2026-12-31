"""Offline release audit regression tests. No external repositories or devices."""
import unittest
from unittest.mock import patch

import release_channels as channels


class ChannelTests(unittest.TestCase):
    def setUp(self):
        self.feeds = {channels.MAIN: ("1.5.0-beta.1", "app"), channels.LEGACY: ("1.5.0-beta.1", "app")}
        self.diff = ""
        self.enterContext(patch.object(channels, "git", self.read))

    def read(self, command, ref, *args):
        if command == "diff":
            return self.diff
        version, tree = self.feeds[ref.split(":")[0]]
        if command == "show":
            return f"slug: spinfx\nversion: {version}\n"
        self.assertEqual(command, "rev-parse")
        return tree

    def test_current_then_future(self):
        channels.compare_feeds("v1.5.0-beta.1")
        self.feeds[channels.MAIN] = ("1.6.0", "new")
        with self.assertRaisesRegex(AssertionError, "behind"):
            channels.compare_feeds("v1.6.0")
        self.feeds[channels.LEGACY] = ("1.6.0", "new")
        channels.compare_feeds("v1.6.0")

    def test_same_version_different_files(self):
        self.feeds[channels.LEGACY] = ("1.5.0-beta.1", "other")
        with self.assertRaisesRegex(AssertionError, "same app"):
            channels.compare_feeds()

    def test_outdated_or_different_tag(self):
        with self.assertRaisesRegex(AssertionError, "tag differs"):
            channels.compare_feeds("v1.4.0")
        self.diff = "spinfx/app.py"
        with self.assertRaisesRegex(AssertionError, "Published app"):
            channels.compare_feeds("v1.5.0-beta.1")


if __name__ == "__main__":
    unittest.main()
