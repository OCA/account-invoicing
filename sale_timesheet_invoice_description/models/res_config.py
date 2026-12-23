# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
# Port to Odoo 19.0 done with AI assistance (Mistral Vibe).

from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    # Default value for the timesheet description rule on new sale orders
    default_timesheet_invoice_description = fields.Selection(
        selection="_get_timesheet_invoice_description",
        string="Timesheet Invoice Description",
        default_model="sale.order",
        default="000",
    )

    @api.model
    def _get_timesheet_invoice_description(self):
        # Reuse the selection defined on sale.order
        return self.env["sale.order"]._get_timesheet_invoice_description()
