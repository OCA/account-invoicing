# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import models


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    def _get_secondary_uom_report_type(self):
        if self.move_id.is_sale_document(include_receipts=True):
            return "sale"
        if self.move_id.is_purchase_document(include_receipts=True):
            return "purchase"
        return None
