# Copyright 2024 ForgeFlow (http://www.forgeflow.com)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).
from odoo import Command
from odoo.tests.common import tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("post_install", "-at_install")
class TestSaleCreditNoteReversal(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.product"].create({"name": "test_product"})
        cls.orders = cls.env["sale.order"]
        for _i in range(3):
            order = cls.env["sale.order"].create(
                {
                    "partner_id": cls.partner.id,
                    "order_line": [
                        Command.create(
                            {
                                "product_id": cls.product.id,
                                "product_uom_qty": 5,
                                "price_unit": 1000.00,
                            }
                        ),
                    ],
                }
            )
            order.action_confirm()
            order.order_line.write({"qty_delivered": 5.0})
            order._create_invoices()
            order.invoice_ids.action_post()
            cls.orders |= order

    def _reverse(self, moves):
        res_model = "account.move.reversal"
        if len(moves) == 1:
            res_model = moves.action_reverse()["res_model"]
        wizard = (
            self.env[res_model]
            .with_context(active_model="account.move", active_ids=moves.ids)
            .create({"journal_id": moves[0].journal_id.id})
        )
        action = wizard.reverse_moves()
        reversals = wizard.new_move_ids
        self.assertEqual(len(reversals), len(moves), action)
        reversals.action_post()
        return reversals

    def test_revert_credit_note_linked_to_orders(self):
        """Reverting posted credit notes (one, then several at once) gives
        customer invoices counted in the sales orders."""
        for orders in (self.orders[0], self.orders[1:]):
            with self.subTest(orders=len(orders)):
                invoices = orders.invoice_ids.filtered(
                    lambda m: m.move_type == "out_invoice" and m.state == "posted"
                )
                credit_notes = self._reverse(invoices)
                self.assertEqual(set(credit_notes.mapped("move_type")), {"out_refund"})
                self.assertEqual(
                    orders.order_line.mapped("qty_invoiced"), [0.0] * len(orders)
                )
                new_invoices = self._reverse(credit_notes)
                self.assertEqual(set(new_invoices.mapped("move_type")), {"out_invoice"})
                self.assertEqual(
                    orders.order_line.mapped("qty_invoiced"), [5.0] * len(orders)
                )
