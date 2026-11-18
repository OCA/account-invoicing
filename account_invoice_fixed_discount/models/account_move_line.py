# Copyright 2017 ForgeFlow S.L.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)

from odoo import api, fields, models
from odoo.tools.float_utils import float_compare, float_is_zero


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    discount_fixed = fields.Monetary(
        string="Discount (Fixed)",
        default=0.0,
        currency_field="currency_id",
        help=(
            "Apply a fixed amount discount to this line. The amount is multiplied by "
            "the quantity of the product."
        ),
    )

    @api.depends("quantity", "discount", "price_unit", "tax_ids", "currency_id")
    def _compute_totals(self):
        """Adjust the computation of the price_subtotal and price_total fields to
        account for the fixed discount amount.

        By using the unrounded calculated discount value, we avoid rounding errors
        in the resulting calculated totals.
        We only need to do this for lines with a fixed discount.

        """
        done_lines = self.env["account.move.line"]
        for line in self:
            if float_is_zero(
                line.discount_fixed, precision_rounding=line.currency_id.rounding
            ):
                continue
            # Pass the actual float value of the discount to the tax computation method.
            discount = line._get_discount_from_fixed_discount()
            line_discount_price_unit = line.price_unit * (1 - (discount / 100.0))
            if line.tax_ids:
                taxes_res = line.tax_ids.compute_all(
                    line_discount_price_unit,
                    quantity=line.quantity,
                    currency=line.currency_id,
                    product=line.product_id,
                    partner=line.partner_id,
                    is_refund=line.is_refund,
                )
                line.price_subtotal = taxes_res["total_excluded"]
                line.price_total = taxes_res["total_included"]
            else:
                # No taxes applied on the line.
                subtotal = line.quantity * line_discount_price_unit
                line.price_total = line.price_subtotal = subtotal

            done_lines |= line

        # Compute the regular totals for regular lines.
        return super(AccountMoveLine, self - done_lines)._compute_totals()

    @api.onchange("price_unit")
    def _onchange_price_unit_discount_fixed(self):
        """A new unit price changes the percentage of a fixed discount. A line
        without fixed discount keeps its percentage discount."""
        if not self.discount_fixed:
            return
        self._onchange_discount_fixed()

    @api.onchange("discount_fixed")
    def _onchange_discount_fixed(self):
        """Compute the discount percentage from the fixed discount.

        A fixed discount of zero leaves the percentage untouched: the line is
        then a regular percentage discount line. This also covers the zero
        written by `_onchange_discount`, which triggers this onchange again in
        the same onchange call.
        """
        currency = self.currency_id or self.company_id.currency_id
        if float_is_zero(self.discount_fixed, precision_rounding=currency.rounding):
            return
        self.discount = self._get_discount_from_fixed_discount()

    @api.onchange("discount")
    def _onchange_discount(self):
        """Turn the line into a percentage discount line when the percentage
        no longer matches the fixed discount.

        The percentage written by `_onchange_discount_fixed` matches the fixed
        discount and triggers this onchange again in the same onchange call, so
        the fixed discount is kept in that case.
        """
        currency = self.currency_id or self.company_id.currency_id
        if float_is_zero(self.discount_fixed, precision_rounding=currency.rounding):
            return
        digits = self._fields["discount"].get_min_display_digits(self.env)
        if (
            float_compare(
                self.discount,
                self._get_discount_from_fixed_discount(),
                precision_digits=digits if digits is not None else 2,
            )
            != 0
        ):
            self.discount_fixed = 0.0

    def _get_discount_from_fixed_discount(self):
        """Calculate the discount percentage from the fixed discount amount."""
        self.ensure_one()
        currency = self.currency_id or self.company_id.currency_id
        if float_is_zero(
            self.discount_fixed, precision_rounding=currency.rounding
        ) or float_is_zero(self.price_unit, precision_rounding=currency.rounding):
            return 0.0

        return (self.discount_fixed / self.price_unit) * 100
