# Copyright 2026 Sobware
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    invoice_display_discount_with_tax = fields.Boolean(
        related="company_id.invoice_display_discount_with_tax",
        readonly=False,
    )
