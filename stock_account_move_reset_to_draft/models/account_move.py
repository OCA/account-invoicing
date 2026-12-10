# Copyright 2024 Tecnativa - Víctor Martínez
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = "account.move"

    def button_draft(self):
        stock_moves = (
            self.filtered(lambda move: move.is_purchase_document())
            .invoice_line_ids._get_stock_moves()
            .filtered(lambda move: move.is_in and move.state == "done")
        )
        with self.env.cr.savepoint():
            result = super().button_draft()
            moves_to_revalue = self.env["stock.move"]
            for move in stock_moves:
                if move.company_currency_id.is_zero(move.value - move._get_value()):
                    continue
                if move.product_id.uom_id.compare(
                    move._get_valued_qty(), move.remaining_qty
                ):
                    raise UserError(
                        self.env._(
                            "The inventory has already been (partially) consumed "
                            "for %(line_name)s.",
                            line_name=move.display_name,
                        )
                    )
                moves_to_revalue |= move
            moves_to_revalue._set_value()
        return result
