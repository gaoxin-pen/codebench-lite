The `pricing` package prices orders in integer cents. Add quantity discounts and tax. Everything that works today must keep working.

`price_order(lines, tiers=None, tax_bps=0)`:

- `tiers` maps a sku to a list of `(min_qty, percent)` pairs, with `min_qty` an `int >= 1` and `percent` an `int` from 1 to 100 (both must be real `int`s: `bool` and `float` are rejected). For a line, look at the pairs of its sku with `min_qty <= qty` and use the one with the largest `min_qty`; no such pair means no discount. Lines of skus not in `tiers` get no discount. Invalid pairs, or two pairs with the same `min_qty` for one sku, raise `ValueError` (checked for all skus up front, even those not in the order).
- Per line: `gross_cents = unit_cents * qty`; `discount_cents = (gross_cents * percent + 50) // 100` (round half up); the line's `total_cents` is `gross_cents - discount_cents` (the net amount, as before when there was no discount).
- `tax_bps` is an `int >= 0` (bool is not accepted, otherwise `ValueError`), tax in basis points (100 bps = 1%). Tax is computed **per line** on the net amount and rounded half up: `tax_cents = (total_cents * tax_bps + 5000) // 10000`.
- Every line dict gains `gross_cents`, `discount_cents`, `tax_cents`. The result keeps `lines` and `subtotal_cents` (sum of the net line totals, before tax), and gains `tax_cents` (sum of the line taxes). `total_cents = subtotal_cents + tax_cents`.
- Existing validation (see `Line`) is unchanged.

`render_receipt(result)` (in `pricing/receipt.py`): each line as before (`<sku> x<qty> <net total>`), with ` (-<discount>)` appended when the line has a discount. Then, only if the result's `tax_cents` is greater than 0, a `SUBTOTAL <amount>` line and a `TAX <amount>` line. Last comes `TOTAL <amount>`. Amounts are formatted with `fmt` from `pricing/money.py`; make `fmt` also accept negative amounts (`-5` gives `-0.05`).
