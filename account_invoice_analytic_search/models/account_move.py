# Copyright 2023 ForgeFlow S.L.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    analytic_account_ids = fields.Many2many(
        comodel_name="account.analytic.account",
        compute="_compute_analytic_accounts",
        store=True,
        string="Analytic Accounts",
        readonly=True,
    )

    @api.depends("invoice_line_ids.analytic_distribution")
    def _compute_analytic_accounts(self):
        for move in self:
            move.analytic_account_ids = (
                move.invoice_line_ids.distribution_analytic_account_ids
            )
