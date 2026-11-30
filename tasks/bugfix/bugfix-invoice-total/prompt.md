Finance reported wrong numbers from `invoice_total` in `invoice.py`:

- An invoice with a subtotal of 105 cents and a 10% discount gets a discount of 10 cents; the discount should be 11 (10.5 rounds half up). Other percentages are also off by a cent in the cheap direction.
- Tax appears to be calculated on the full subtotal even when a discount applies. For lines `[(1999, 2), (500, 1)]` with 10% discount and 8% tax the tax should be based on the discounted amount.
- A 100% discount (a fully comped invoice) is rejected with `ValueError`, although 100 is documented as allowed.

Fix the code so it behaves as documented. Keep the function names and return format.
