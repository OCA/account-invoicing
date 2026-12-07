from odoo.tests.common import TransactionCase, tagged

from .. import __manifest__  # noqa: F401


@tagged("post_install", "-at_install")
class TestPurchaseCreateBillButton(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test Vendor"})
        cls.product = cls.env["product.product"].create(
            {
                "name": "Test Product",
                "type": "consu",
                "purchase_method": "purchase",
            }
        )
        cls.purchase_order = cls.env["purchase.order"].create(
            {
                "partner_id": cls.partner.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": cls.product.id,
                            "product_qty": 1.0,
                            "price_unit": 100.0,
                        },
                    )
                ],
            }
        )

    def test_purchase_order_form_view_contains_create_bill_buttons(self):
        view = self.env.ref("purchase_create_bill_button.purchase_order_view_form")
        self.assertEqual(view.model, "purchase.order")
        form_view = self.env["purchase.order"].get_view(view_type="form")
        self.assertIn("action_create_invoice", form_view["arch"])
        self.assertIn("Create Bill", form_view["arch"])

    def test_create_bill_from_purchase_order(self):
        self.purchase_order.button_confirm()
        self.assertEqual(self.purchase_order.state, "purchase")
        action = self.purchase_order.with_context(
            create_bill=True
        ).action_create_invoice()
        self.assertEqual(action["res_model"], "account.move")
        self.assertTrue(self.purchase_order.invoice_ids)
        self.assertEqual(self.purchase_order.invoice_ids[0].move_type, "in_invoice")
