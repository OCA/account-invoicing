# Copyright 2026 NICO SOLUTIONS - ENGINEERING & IT
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    invoice_qr_code_logo_mode = fields.Selection(
        related="company_id.invoice_qr_code_logo_mode",
        readonly=False,
    )

    invoice_qr_code_custom_logo = fields.Image(
        related="company_id.invoice_qr_code_custom_logo",
        readonly=False,
    )
