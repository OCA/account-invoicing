# Copyright 2025 BCIM - Jacques-Etienne Baudoux <je@bcim.be>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import models


class AccountMove(models.Model):
    _inherit = "account.move"

    def _get_invoice_computed_reference(self):
        self.ensure_one()
        transaction = self.sudo().transaction_ids.filtered(
            lambda tx: tx._is_payment_reference_of(self)
        )[:1]
        return transaction.reference or super()._get_invoice_computed_reference()

    def _has_standard_payment_reference(self):
        """Whether the reference is the one Odoo gives without transaction"""
        self.ensure_one()
        standard_reference = super()._get_invoice_computed_reference()
        return (self.payment_reference or "") == (standard_reference or "")
