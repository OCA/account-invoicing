# Copyright 2021 Camptocamp SA
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)
from odoo import api, fields, models
from odoo.exceptions import AccessError


class ResPartner(models.Model):
    _inherit = "res.partner"

    invoice_section_name_scheme = fields.Char(
        help="This is the name of the sections on invoices when generated from "
        "sales orders. Keep empty to use default. You can use a python "
        "expression with the 'object' (representing sale order) and 'time'"
        " variables."
    )

    @api.constrains("invoice_section_name_scheme")
    def _check_invoice_section_name_scheme(self):
        """Only the dedicated group may set the scheme, on create and on write"""
        if (
            not self.env.su
            and any(partner.invoice_section_name_scheme for partner in self)
            and not self.env.user.has_group(
                "account_invoice_section_sale_order."
                "group_sale_order_invoice_section_name"
            )
        ):
            raise AccessError(
                self.env._(
                    "You are not allowed to customize the section name on invoices."
                )
            )
