# Copyright 2019 Digital5 S.L.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class AccountMove(models.Model):
    _inherit = "account.move"

    @api.onchange("purchase_vendor_bill_id", "purchase_id")
    def _onchange_purchase_auto_complete(self):
        """
        After the creation of the lines, delete the zero quantity lines
        if the journal is marked as such.
        """
        purchase = self.purchase_vendor_bill_id.purchase_order_id
        res = super()._onchange_purchase_auto_complete()

        if purchase and self.journal_id and self.journal_id.avoid_zero_lines:
            zero_lines = self.invoice_line_ids.filtered(
                lambda line: (
                    line.product_uom_id.is_zero(line.quantity)
                    and line.purchase_line_id.order_id == purchase
                )
            )
            self.invoice_line_ids -= zero_lines

        return res
