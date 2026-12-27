import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from oee_monitor.plc import PLCClient, PLCError, TAGS


class ReadOnlyStub:
    def __init__(self, replies):
        self.replies = replies
        self.requests = []

    def Read(self, tags):
        self.requests.append(tags)
        return self.replies


def replies():
    return [SimpleNamespace(TagName=tag, Status="Success", Value=i + 1)
            for i, tag in enumerate(TAGS.values())]


def client(rows):
    obj = PLCClient.__new__(PLCClient)
    obj._plc = ReadOnlyStub(rows)
    return obj


class TestPLCRead(unittest.TestCase):
    def test_reordered_responses_are_bound_by_tag(self):
        rows = replies()
        expected = client(rows).read()
        reordered = client(list(reversed(rows)))
        actual = reordered.read()
        self.assertEqual(actual.state, expected.state)
        self.assertEqual(actual.total, expected.total)
        self.assertEqual(actual.run_s, expected.run_s)
        self.assertEqual(actual.alarm_word, expected.alarm_word)
        self.assertEqual(reordered._plc.requests, [list(TAGS.values())])

    def test_missing_and_unexpected_tags_are_rejected(self):
        rows = replies()
        for bad in (rows[:-1], rows + [SimpleNamespace(
                TagName="N99:0", Status="Success", Value=1)]):
            with self.subTest(count=len(bad)), self.assertRaises(PLCError):
                client(bad).read()

    def test_duplicate_status_and_empty_value_are_rejected(self):
        duplicate = replies()
        duplicate[-1] = duplicate[0]
        failed = replies()
        failed[0].Status = "Failure"
        empty = replies()
        empty[0].Value = None
        for bad in (duplicate, failed, empty):
            with self.subTest(rows=bad), self.assertRaises(PLCError):
                client(bad).read()


if __name__ == "__main__":
    unittest.main()
