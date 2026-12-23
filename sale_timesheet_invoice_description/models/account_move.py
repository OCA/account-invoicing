# Copyright 2020 Akretion - Clément Mombereau
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
# Port to Odoo 19.0 done with AI assistance (Mistral Vibe).

from odoo import fields, models
from odoo.fields import Domain


class AccountMove(models.Model):
    _inherit = "account.move"

    def _link_timesheets_to_invoice_line(self, start_date=None, end_date=None):
        """Search timesheets from the given period and link each timesheet to its
        related invoice line (instead of only to the invoice itself).

        Mimics '_link_timesheets_to_invoice' in the native 'sale_timesheet' module.
        """
        move_ids = self.filtered(
            lambda i: i.move_type == "out_invoice" and i.state == "draft"
        )

        for aml in move_ids.invoice_line_ids:
            # Keep only the sale lines invoiced on delivery of a timesheet service.
            # In Odoo 19 the former _get_sale_line_delivery() helper of
            # sale_timesheet no longer exists, so the filter is inlined here.
            sale_line_delivery = aml.sale_line_ids.filtered(
                lambda sol: sol.product_id.invoice_policy == "delivery"
                and sol.product_id.service_type == "timesheet"
            )
            if sale_line_delivery:
                # Timesheets already linked to THIS invoice by sale_timesheet's
                # _link_timesheets_to_invoice(). The native v19 domain helper
                # _timesheet_domain_get_invoiced_lines() cannot be reused here:
                # it only matches timesheets with timesheet_invoice_id = False,
                # but by the time this method runs they are already set.
                domain = Domain(
                    [
                        ("so_line", "in", sale_line_delivery.ids),
                        ("project_id", "!=", False),
                        ("timesheet_invoice_id", "=", aml.move_id.id),
                    ]
                )
                if start_date:
                    domain &= Domain("date", ">=", start_date)
                if end_date:
                    domain &= Domain("date", "<=", end_date)

                timesheets = self.env["account.analytic.line"].sudo().search(domain)
                timesheets.write({"timesheet_invoice_line_id": aml.id})


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    timesheet_ids = fields.One2many(
        "account.analytic.line",
        "timesheet_invoice_line_id",
        string="Timesheets",
        readonly=True,
        copy=False,
    )

    # Both fields are filled by sale order line's _prepare_invoice_line()
    timesheet_invoice_description = fields.Char()
    timesheet_invoice_split = fields.Boolean("Split Order lines by timesheets")
