# Copyright 2026 ForgeFlow S.L. (https://www.forgeflow.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResPartnerBank(models.Model):
    _inherit = "res.partner.bank"

    currency_id = fields.Many2one(
        "res.currency",
        help="Currency of the bank account. Invoices in another currency will "
        "not propose this account when one in their currency exists.",
    )
