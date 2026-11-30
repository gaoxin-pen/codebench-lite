import unittest

from invoice import invoice_total, percent_of


class InvoiceTest(unittest.TestCase):
    def test_percent_of_half_up(self):
        self.assertEqual(percent_of(105, 10), 11)
        self.assertEqual(percent_of(104, 10), 10)
        self.assertEqual(percent_of(1, 50), 1)
        self.assertEqual(percent_of(0, 20), 0)

    def test_percent_of_exact(self):
        self.assertEqual(percent_of(1000, 25), 250)

    def test_no_discount_no_tax(self):
        r = invoice_total([(250, 4), (99, 1)])
        self.assertEqual(r, {"subtotal": 1099, "discount": 0, "tax": 0, "total": 1099})

    def test_full_example(self):
        r = invoice_total([(1999, 2), (500, 1)], discount_percent=10, tax_percent=8)
        self.assertEqual(r["subtotal"], 4498)
        self.assertEqual(r["discount"], 450)
        self.assertEqual(r["tax"], 324)
        self.assertEqual(r["total"], 4372)

    def test_discount_rounds_half_up(self):
        r = invoice_total([(105, 1)], discount_percent=10)
        self.assertEqual(r["discount"], 11)
        self.assertEqual(r["total"], 94)

    def test_tax_only(self):
        r = invoice_total([(1000, 1)], tax_percent=7)
        self.assertEqual(r["tax"], 70)
        self.assertEqual(r["total"], 1070)

    def test_full_discount_allowed(self):
        r = invoice_total([(500, 2)], discount_percent=100, tax_percent=20)
        self.assertEqual(r["discount"], 1000)
        self.assertEqual(r["tax"], 0)
        self.assertEqual(r["total"], 0)

    def test_invalid_percentages(self):
        with self.assertRaises(ValueError):
            invoice_total([(100, 1)], discount_percent=101)
        with self.assertRaises(ValueError):
            invoice_total([(100, 1)], discount_percent=-1)
        with self.assertRaises(ValueError):
            invoice_total([(100, 1)], tax_percent=-5)

    def test_empty_invoice(self):
        self.assertEqual(invoice_total([])["total"], 0)


if __name__ == "__main__":
    unittest.main()
