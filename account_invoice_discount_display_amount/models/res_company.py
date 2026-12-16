# Copyright 2026 Sobware
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    invoice_display_discount_with_tax = fields.Boolean(
        string="Show the Invoice Discount with TAX",
        default=True,
    )
