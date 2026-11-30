import unittest

from cidr import ip_to_int, cidr_range, cidr_contains


class IpTest(unittest.TestCase):
    def test_values(self):
        self.assertEqual(ip_to_int("1.2.3.4"), 16909060)
        self.assertEqual(ip_to_int("0.0.0.0"), 0)
        self.assertEqual(ip_to_int("255.255.255.255"), 4294967295)
        self.assertEqual(ip_to_int("192.168.0.1"), 3232235521)

    def test_invalid(self):
        bad = ["", "1.2.3", "1.2.3.4.5", "256.0.0.1", "1.2.3.04", "1..2.3", "a.b.c.d", " 1.2.3.4",
               "1.2.3.4 ", "-1.2.3.4", "+1.2.3.4", "1.2.3.1000", "1.2.3.4.", "١.2.3.4"]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    ip_to_int(text)


class RangeTest(unittest.TestCase):
    def test_ranges(self):
        cases = {
            "10.1.2.0/24": ("10.1.2.0", "10.1.2.255"),
            "10.1.2.3/24": ("10.1.2.0", "10.1.2.255"),
            "192.168.1.77/32": ("192.168.1.77", "192.168.1.77"),
            "0.0.0.0/0": ("0.0.0.0", "255.255.255.255"),
            "172.16.5.9/12": ("172.16.0.0", "172.31.255.255"),
            "200.100.50.25/31": ("200.100.50.24", "200.100.50.25"),
            "1.2.3.4/0": ("0.0.0.0", "255.255.255.255"),
        }
        for cidr, (a, b) in cases.items():
            with self.subTest(cidr=cidr):
                self.assertEqual(cidr_range(cidr), (ip_to_int(a), ip_to_int(b)))

    def test_invalid(self):
        for cidr in ["1.2.3.4", "1.2.3.4/33", "1.2.3.4/", "1.2.3.4/-1", "1.2.3.4/08", "1.2.3/24", "1.2.3.4/24/1",
                     "1.2.3.4/+8", "1.2.3.4/ 8", "1.2.3.4/100", "/8"]:
            with self.subTest(cidr=cidr):
                with self.assertRaises(ValueError):
                    cidr_range(cidr)


class ContainsTest(unittest.TestCase):
    def test_membership(self):
        cases = [
            ("10.0.0.0/8", "10.255.255.255", True),
            ("10.0.0.0/8", "11.0.0.0", False),
            ("10.0.0.0/8", "9.255.255.255", False),
            ("192.168.1.0/24", "192.168.1.0", True),
            ("192.168.1.0/24", "192.168.2.0", False),
            ("192.168.1.5/32", "192.168.1.5", True),
            ("192.168.1.5/32", "192.168.1.6", False),
            ("0.0.0.0/0", "8.8.8.8", True),
        ]
        for cidr, ip, want in cases:
            with self.subTest(cidr=cidr, ip=ip):
                self.assertIs(cidr_contains(cidr, ip), want)

    def test_invalid_args(self):
        with self.assertRaises(ValueError):
            cidr_contains("10.0.0.0/8", "10.0.0")
        with self.assertRaises(ValueError):
            cidr_contains("10.0.0.0/40", "10.0.0.1")


if __name__ == "__main__":
    unittest.main()
