import unittest

from duration import format_duration


class DurationTest(unittest.TestCase):
    def test_seconds_only(self):
        self.assertEqual(format_duration(45), "45s")

    def test_minutes_and_seconds(self):
        self.assertEqual(format_duration(90), "1m 30s")

    def test_exact_minute(self):
        self.assertEqual(format_duration(120), "2m")

    def test_exact_hour(self):
        self.assertEqual(format_duration(3600), "1h")

    def test_hours_minutes_seconds(self):
        self.assertEqual(format_duration(3661), "1h 1m 1s")

    def test_hour_and_seconds_skips_minutes(self):
        self.assertEqual(format_duration(3605), "1h 5s")

    def test_no_day_rollover(self):
        self.assertEqual(format_duration(100000), "27h 46m 40s")

    def test_zero(self):
        self.assertEqual(format_duration(0), "0s")

    def test_negative(self):
        with self.assertRaises(ValueError):
            format_duration(-1)


if __name__ == "__main__":
    unittest.main()
