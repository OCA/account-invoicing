# Copyright 2016 Acsone SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.float_utils import float_compare
from odoo.tools.misc import format_amount

GROUP_AICT = "account_invoice_check_total.group_supplier_inv_check_total"


class AccountMove(models.Model):
    _inherit = "account.move"

    check_total = fields.Monetary(
        string="Verification Total",
        readonly=True,
        copy=False,
        store=True,
    )
    check_total_display_difference = fields.Monetary(
        string="Total Difference", compute="_compute_total_display_difference"
    )

    @api.depends("check_total", "amount_total")
    def _compute_total_display_difference(self):
        for invoice in self:
            invoice.check_total_display_difference = invoice.currency_id.round(
                invoice.check_total - invoice.amount_total
            )

    def action_post(self):
        for inv in self:
            if (
                self.env.user.has_group(GROUP_AICT)
                and inv.move_type in ("in_invoice", "in_refund")
                and float_compare(
                    inv.check_total,
                    inv.amount_total,
                    precision_rounding=inv.currency_id.rounding,
                )
                != 0
            ):
                raise ValidationError(
                    self.env._(
                        "Please verify the price of the invoice!\n"
                        "The total amount (%(amount_total)s) does not match "
                        "the Verification Total amount (%(check_total)s)!\n"
                        "There is a difference of %(diff)s",
                        amount_total=format_amount(
                            self.env, inv.amount_total, inv.currency_id
                        ),
                        check_total=format_amount(
                            self.env, inv.check_total, inv.currency_id
                        ),
                        diff=format_amount(
                            self.env,
                            inv.check_total_display_difference,
                            inv.currency_id,
                        ),
                    )
                )
        return super().action_post()

    def _reverse_moves(self, default_values_list=None, cancel=False):
        reverse_moves = super()._reverse_moves(default_values_list, cancel)
        for reverse_move in reverse_moves:
            if reverse_move.reversed_entry_id.move_type in ["in_invoice", "in_refund"]:
                reverse_move.check_total = reverse_move.reversed_entry_id.check_total
        return reverse_moves
