# Copyright 2022 Manuel Regidor <manuel.regidor@sygel.es>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    discount_total = fields.Monetary(compute="_compute_discount_amount", store=True)
    price_total_no_discount = fields.Monetary(
        compute="_compute_discount_amount", string="Total Without Discount", store=True
    )
    price_subtotal_no_discount = fields.Monetary(
        compute="_compute_discount_amount",
        string="Subtotal Without Discount",
        store=True,
    )
    discount_subtotal = fields.Monetary(
        compute="_compute_discount_amount",
        store=True,
    )

    @api.depends("discount", "price_total", "price_subtotal")
    def _compute_discount_amount(self):
        invoice_lines_discount = self.filtered(lambda a: a.display_type == "product")
        for line in invoice_lines_discount:
            price_total_no_discount = line.price_total
            discount_total = 0
            price_subtotal_no_discount = line.price_subtotal
            discount_subtotal = 0
            if line.discount:
                taxes = line.tax_ids.compute_all(
                    line.price_unit,
                    line.move_id.currency_id,
                    line.quantity,
                    product=line.product_id,
                    partner=line.partner_id,
                )
                price_total_no_discount = taxes["total_included"]
                discount_total = price_total_no_discount - line.price_total
                price_subtotal_no_discount = taxes["total_excluded"]
                discount_subtotal = price_subtotal_no_discount - line.price_subtotal
            line.update(
                {
                    "discount_total": discount_total,
                    "price_total_no_discount": price_total_no_discount,
                    "discount_subtotal": discount_subtotal,
                    "price_subtotal_no_discount": price_subtotal_no_discount,
                }
            )

        # Lines that are not invoice lines are excluded
        (self - invoice_lines_discount).update(
            {
                "discount_total": 0.0,
                "price_total_no_discount": 0.0,
                "discount_subtotal": 0.0,
                "price_subtotal_no_discount": 0.0,
            }
        )
