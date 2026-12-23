# Copyright 2024 ForgeFlow (http://www.forgeflow.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import models


class AccountMove(models.Model):
    _inherit = "account.move"

    def _compute_partner_bank_id(self):
        res = super()._compute_partner_bank_id()
        for move in self:
            bank = move.partner_bank_id
            currency = move.currency_id
            if not bank.currency_id or not currency or bank.currency_id == currency:
                continue
            # Same candidates and order as the standard, keeping only the
            # accounts without currency or in the invoice currency
            candidates = move.bank_partner_id.bank_ids.filtered_domain(
                [
                    *self.env["res.partner.bank"]._check_company_domain(
                        move.company_id
                    ),
                    ("active", "=", True),
                    ("currency_id", "in", [False, currency.id]),
                ]
            ).sorted(lambda b: not b.allow_out_payment)
            if candidates:
                move.partner_bank_id = candidates[:1]
        return res
