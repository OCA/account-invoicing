# Copyright 2026 NICO SOLUTIONS - ENGINEERING & IT (https://www.nico-solutions.de)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class BaseDocumentLayout(models.TransientModel):
    _inherit = "base.document.layout"

    invoice_qr_code_logo_mode = fields.Selection(
        related="company_id.invoice_qr_code_logo_mode", readonly=False
    )
    invoice_qr_code_custom_logo = fields.Image(
        related="company_id.invoice_qr_code_custom_logo", readonly=False
    )

    @api.depends(
        "qr_code",
        "account_number",
        "invoice_qr_code_logo_mode",
        "invoice_qr_code_custom_logo",
    )
    def _compute_preview(self):
        return super()._compute_preview()
