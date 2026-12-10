# Copyright 2026 - Moduon
# License AGPL-3.0 or later (https://www.gnuorg/licenses/agpl.html).

from odoo import api, models


class AccountMoveSend(models.AbstractModel):
    _inherit = "account.move.send"

    @api.model
    def _get_move_constraints(self, move):
        constraints = super()._get_move_constraints(move)
        if move.is_purchase_document(include_receipts=False) and (
            move.self_invoice_number or move.set_self_invoice
        ):
            # Self invoices are vendor bills sent to the supplier, even in draft
            constraints.pop("not_posted", None)
            constraints.pop("not_sale_document", None)
        return constraints
