# Copyright 2020 ForgeFlow S.L.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    invoice_warn_msg = fields.Text(
        "Message for Invoice",
        help="If set, this message is shown as a warning on the draft customer "
        "invoices and credit notes of this partner and of its contacts.",
    )
