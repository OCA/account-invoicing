# Copyright 2021 ForgeFlow (http://www.forgeflow.com)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).
from odoo import Command
from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("post_install", "-at_install")
class TestSaleLineRefundToInvoiceQty(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test"})
        cls.product = cls.env["product.product"].create(
            {"name": "test_product", "type": "consu"}
        )
        cls.order = cls.env["sale.order"].create(
            {
                "partner_id": cls.partner.id,
                "order_line": [
                    Command.create(
                        {
                            "name": cls.product.name,
                            "product_id": cls.product.id,
                            "product_uom_qty": 5,
                            "product_uom_id": cls.product.uom_id.id,
                            "price_unit": 1000.00,
                        }
                    ),
                ],
            }
        )
        cls.order.action_confirm()
        cls.order.order_line[0].write({"qty_delivered": 5.0})
        cls.order._create_invoices()
        cls.invoice = cls.order.invoice_ids[0]
        cls.invoice.action_post()

    def move_reversal_wiz(self, move):
        wizard = (
            self.env["account.move.reversal"]
            .with_context(active_model="account.move", active_ids=[move.id])
            .create({"journal_id": move.journal_id.id})
        )
        return wizard

    def test_refund_qty_not_to_reinvoice(self):
        """
        Test that the quantities refunded are not considered as quantities to
        reinvoice in the sales order line, when the boolean is checked.
        """
        self.assertEqual(self.order.order_line[0].qty_invoiced, 5.0)
        self.assertEqual(self.order.order_line[0].qty_invoiced_posted, 5.0)
        reversal_wizard = self.move_reversal_wiz(self.invoice)
        reversal_wizard.write({"sale_qty_to_reinvoice": False})
        credit_note = self.env["account.move"].browse(
            reversal_wizard.reverse_moves()["res_id"]
        )
        for line in credit_note.line_ids:
            self.assertFalse(line.sale_qty_to_reinvoice)
        self.assertEqual(self.order.order_line[0].qty_invoiced, 5.0)
        self.assertEqual(self.order.order_line[0].qty_invoiced_posted, 5.0)
        self.assertEqual(self.order.order_line[0].qty_to_invoice, 0.0)
        self.assertEqual(self.order.order_line[0].qty_refunded_not_invoiceable, 5.0)
        # Check after posting credit note
        credit_note.action_post()
        self.assertEqual(self.order.order_line[0].qty_invoiced_posted, 5.0)

    def test_refund_qty_to_reinvoice(self):
        """
        Test that the quantities refunded are considered as quantities to
        reinvoice in the sales order line, when the boolean is left unchecked.
        """
        self.assertEqual(self.order.order_line[0].qty_invoiced, 5.0)
        self.assertEqual(self.order.order_line[0].qty_invoiced_posted, 5.0)
        reversal_wizard = self.move_reversal_wiz(self.invoice)
        credit_note = self.env["account.move"].browse(
            reversal_wizard.reverse_moves()["res_id"]
        )
        for line in credit_note.line_ids:
            self.assertTrue(line.sale_qty_to_reinvoice)
        self.assertEqual(self.order.order_line[0].qty_invoiced, 0.0)
        self.assertEqual(self.order.order_line[0].qty_invoiced_posted, 5.0)
        self.assertEqual(self.order.order_line[0].qty_to_invoice, 5.0)
        self.assertEqual(self.order.order_line[0].qty_refunded_not_invoiceable, 0.0)
        # Check after posting credit note
        credit_note.action_post()
        self.assertEqual(self.order.order_line[0].qty_invoiced_posted, 0.0)

    def test_refund_down_payment_not_to_reinvoice(self):
        """
        A credited down payment is no longer invoiced, even when the credit
        note is not to be reinvoiced, so the final invoice does not deduct it.
        """
        down_payment = (
            self.env["sale.advance.payment.inv"]
            .with_context(
                active_model="sale.order",
                active_ids=self.order.ids,
                active_id=self.order.id,
            )
            .create({"advance_payment_method": "percentage", "amount": 30.0})
            ._create_invoices(self.order)
        )
        down_payment.action_post()
        dp_line = self.order.order_line.filtered(
            lambda line: line.is_downpayment and not line.display_type
        )
        self.assertEqual(dp_line.qty_invoiced, 1.0)
        reversal_wizard = self.move_reversal_wiz(down_payment)
        reversal_wizard.write({"sale_qty_to_reinvoice": False})
        credit_note = self.env["account.move"].browse(
            reversal_wizard.reverse_moves()["res_id"]
        )
        credit_note.action_post()
        self.assertEqual(dp_line.qty_invoiced, 0.0)
        self.assertEqual(dp_line.qty_invoiced_posted, 0.0)
        self.assertEqual(dp_line.qty_to_invoice, 0.0)
        self.assertEqual(dp_line.qty_refunded_not_invoiceable, 0.0)
        self.assertNotIn(dp_line, self.order._get_invoiceable_lines(final=True))
