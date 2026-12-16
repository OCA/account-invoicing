# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.exceptions import UserError
from odoo.fields import Command

from odoo.addons.base.tests.common import BaseCommon


class TestAccountMovePricelist(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(
            context=dict(
                cls.env.context,
                force_check_currency=True,
                force_compute_currency=True,
            )
        )
        cls.AccountMove = cls.env["account.move"]
        cls.ProductPricelist = cls.env["product.pricelist"]
        cls.FiscalPosition = cls.env["account.fiscal.position"]
        cls.group_discount = cls.env.ref("sale.group_discount_per_so_line")
        cls.fiscal_position = cls.FiscalPosition.create(
            {"name": "Test Fiscal Position", "active": True}
        )
        cls.journal_sale = cls.env["account.journal"].create(
            {"name": "Test sale journal", "type": "sale", "code": "TEST_SJ"}
        )
        cls._dp = cls.env["decimal.precision"].precision_get("Product Price")
        # Make sure the currency of the company is USD, as this not always happens
        # To be removed in V17: https://github.com/odoo/odoo/pull/107113
        cls.company = cls.env.company
        cls.env.cr.execute(
            "UPDATE res_company SET currency_id = %s WHERE id = %s",
            (cls.env.ref("base.USD").id, cls.company.id),
        )
        cls.a_receivable = cls.env["account.account"].create(
            {
                "name": "Test receivable account",
                "code": "TESTRA",
                "account_type": "asset_receivable",
                "reconcile": True,
            }
        )
        cls.product = cls.env["product.template"].create(
            {"name": "Product Test", "list_price": 100.00}
        )
        cls.product2 = cls.env["product.template"].create(
            {"name": "Product Test 2", "list_price": 100.00}
        )
        cls.product_product = cls.env["product.product"].create(
            {
                "name": "Test Product",
                "list_price": 100,
                "taxes_id": False,
            }
        )
        cls.combos = cls.env["product.combo"].create(
            [
                {
                    "name": "Product Combo",
                    "combo_item_ids": [
                        Command.create(
                            {"product_id": cls.product_product.id, "extra_price": 0}
                        )
                    ],
                }
            ]
        )

        cls.product3 = cls.env["product.product"].create(
            {
                "list_price": 100,
                "name": "Desk Combo",
                "type": "combo",
                "taxes_id": False,
                "combo_ids": [Command.set(cls.combos.ids)],
            }
        )
        cls.sale_pricelist = cls.ProductPricelist.create(
            {
                "name": "Test Sale pricelist",
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "1_product",
                            "compute_price": "fixed",
                            "fixed_price": 60.00,
                            "product_tmpl_id": cls.product.id,
                        },
                    )
                ],
            }
        )
        cls.sale_pricelist2 = cls.ProductPricelist.create(
            {
                "name": "Test Sale pricelist 2",
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "1_product",
                            "compute_price": "fixed",
                            "fixed_price": 60.00,
                            "product_tmpl_id": cls.product2.id,
                        },
                    )
                ],
            }
        )
        cls.sale_pricelist3 = cls.ProductPricelist.create(
            {
                "name": "Test Sale pricelist 3",
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "1_product",
                            "compute_price": "fixed",
                            "fixed_price": 0.00,
                            "product_tmpl_id": cls.product.id,
                        },
                    )
                ],
            }
        )
        cls.sale_pricelist4 = cls.ProductPricelist.create(
            {
                "name": "Test Sale pricelist 4",
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "1_product",
                            "compute_price": "percentage",
                            "percent_price": 0.00,
                            "product_tmpl_id": cls.product.id,
                        },
                    )
                ],
            }
        )
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "Test Partner",
                "property_product_pricelist": cls.sale_pricelist.id,
                "property_account_receivable_id": cls.a_receivable.id,
                "property_account_position_id": cls.fiscal_position.id,
            }
        )
        cls.sale_pricelist_fixed_without_discount = cls.ProductPricelist.create(
            {
                "name": "Test Sale pricelist",
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "1_product",
                            "compute_price": "fixed",
                            "fixed_price": 60.00,
                            "product_tmpl_id": cls.product.id,
                        },
                    )
                ],
            }
        )
        cls.sale_pricelist_with_discount = cls.ProductPricelist.create(
            {
                "name": "Test Sale pricelist - 2",
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "1_product",
                            "compute_price": "percentage",
                            "percent_price": 10.0,
                            "product_tmpl_id": cls.product.id,
                        },
                    )
                ],
            }
        )
        cls.sale_pricelist_without_discount = cls.ProductPricelist.create(
            {
                "name": "Test Sale pricelist - 3",
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "1_product",
                            "compute_price": "percentage",
                            "percent_price": 10.0,
                            "product_tmpl_id": cls.product.id,
                        },
                    )
                ],
            }
        )
        cls.euro_currency = cls.env.ref("base.EUR")
        cls.euro_currency.active = True
        cls.usd_currency = cls.env.ref("base.USD")
        cls.sale_pricelist_with_discount_in_euros = cls.ProductPricelist.create(
            {
                "name": "Test Sale pricelist - 4",
                "currency_id": cls.euro_currency.id,
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "1_product",
                            "compute_price": "percentage",
                            "percent_price": 10.0,
                            "product_tmpl_id": cls.product.id,
                        },
                    )
                ],
            }
        )
        cls.sale_pricelist_without_discount_in_euros = cls.ProductPricelist.create(
            {
                "name": "Test Sale pricelist - 5",
                "currency_id": cls.euro_currency.id,
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "1_product",
                            "compute_price": "percentage",
                            "percent_price": 10.0,
                            "product_tmpl_id": cls.product.id,
                        },
                    )
                ],
            }
        )
        cls.sale_pricelist_fixed_with_discount_in_euros = cls.ProductPricelist.create(
            {
                "name": "Test Sale pricelist - 6",
                "currency_id": cls.euro_currency.id,
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "1_product",
                            "compute_price": "fixed",
                            "fixed_price": 60.00,
                            "product_tmpl_id": cls.product.id,
                        },
                    )
                ],
            }
        )
        cls.sale_pricelist_fixed_wo_disc_euros = cls.ProductPricelist.create(
            {
                "name": "Test Sale pricelist - 7",
                "currency_id": cls.euro_currency.id,
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "1_product",
                            "compute_price": "fixed",
                            "fixed_price": 60.00,
                            "product_tmpl_id": cls.product.id,
                        },
                    )
                ],
            }
        )
        cls.invoice = cls.AccountMove.create(
            {
                "partner_id": cls.partner.id,
                "move_type": "out_invoice",
                "invoice_line_ids": [
                    Command.create(
                        {
                            "product_id": cls.product.product_variant_ids[:1].id,
                            "name": "Test line",
                            "quantity": 1.0,
                            "price_unit": 100.00,
                        },
                    ),
                    Command.create(
                        {
                            "product_id": cls.product.product_variant_ids[:2].id,
                            "name": "Test line 2",
                            "quantity": 1.0,
                            "price_unit": 100.00,
                        },
                    ),
                ],
            }
        )
        cls.invoice_combo = cls.AccountMove.create(
            {
                "partner_id": cls.partner.id,
                "move_type": "out_invoice",
                "invoice_line_ids": [
                    Command.create(
                        {
                            "product_id": cls.product3.id,
                            "name": "Test line",
                            "quantity": 1.0,
                            "price_unit": 100.00,
                        },
                    ),
                ],
            }
        )
        # Fix currency rate of EUR -> USD to 1.5289
        usd_currency = cls.env["res.currency"].search([("name", "=", "USD")])
        usd_rates = cls.env["res.currency.rate"].search(
            [("currency_id", "=", usd_currency.id)]
        )
        usd_rates.unlink()
        cls.env["res.currency.rate"].create(
            {
                "currency_id": usd_currency.id,
                "rate": 1.5289,
                "create_date": "2010-01-01",
                "write_date": "2010-01-01",
            }
        )

    def test_01_account_invoice_pricelist(self):
        self.assertEqual(
            self.invoice.pricelist_id,
            self.invoice.partner_id.property_product_pricelist,
        )

    def test_02_account_invoice_change_pricelist(self):
        self.env.user.write({"groups_id": [Command.clear()]})
        self.invoice.pricelist_id = self.sale_pricelist.id
        self.invoice.button_update_prices_from_pricelist()
        invoice_line = self.invoice.invoice_line_ids[:1]
        self.assertEqual(invoice_line.price_unit, 60.00)
        self.assertEqual(invoice_line.discount, 0.00)

    def test_03_account_invoice_pricelist_without_discount(self):
        self.env.user.write({"groups_id": [Command.link(self.group_discount.id)]})
        self.invoice.pricelist_id = self.sale_pricelist_fixed_without_discount.id
        self.invoice.button_update_prices_from_pricelist()
        invoice_line = self.invoice.invoice_line_ids[:1]
        self.assertEqual(invoice_line.price_unit, 60)
        self.assertEqual(invoice_line.discount, 0.00)

    def test_04_account_invoice_with_discount_change_pricelist(self):
        self.env.user.write({"groups_id": [Command.clear()]})
        self.invoice.pricelist_id = self.sale_pricelist_with_discount.id
        self.invoice.button_update_prices_from_pricelist()
        invoice_line = self.invoice.invoice_line_ids[:1]
        self.assertEqual(invoice_line.price_unit, 90.00)
        self.assertEqual(invoice_line.discount, 0.00)

    def test_05_account_invoice_without_discount_change_pricelist(self):
        self.env.user.write({"groups_id": [Command.link(self.group_discount.id)]})
        self.invoice.pricelist_id = self.sale_pricelist_without_discount.id
        self.invoice.button_update_prices_from_pricelist()
        invoice_line = self.invoice.invoice_line_ids[:1]
        self.assertEqual(invoice_line.price_unit, 100.00)
        self.assertEqual(invoice_line.discount, 10.00)

    def test_06_account_invoice_pricelist_with_discount_secondary_currency(self):
        self.env.user.write({"groups_id": [Command.clear()]})
        self.invoice.pricelist_id = self.sale_pricelist_with_discount_in_euros.id
        self.invoice.button_update_prices_from_pricelist()
        invoice_line = self.invoice.invoice_line_ids[:1]
        self.assertAlmostEqual(invoice_line.price_unit, 75.55, places=self._dp)
        self.assertEqual(invoice_line.discount, 0.00)

    def test_07_account_invoice_pricelist_without_discount_secondary_currency(self):
        self.env.user.write({"groups_id": [Command.link(self.group_discount.id)]})
        self.invoice.pricelist_id = self.sale_pricelist_without_discount_in_euros.id
        self.invoice.button_update_prices_from_pricelist()
        invoice_line = self.invoice.invoice_line_ids[:1]
        self.assertAlmostEqual(invoice_line.price_unit, 83.94, places=self._dp)
        self.assertAlmostEqual(invoice_line.discount, 10.00)

    def test_08_account_invoice_fixed_pricelist_with_discount_secondary_currency(self):
        self.env.user.write({"groups_id": [Command.clear()]})
        self.invoice.pricelist_id = self.sale_pricelist_fixed_with_discount_in_euros.id
        self.invoice.button_update_prices_from_pricelist()
        invoice_line = self.invoice.invoice_line_ids[:1]
        self.assertAlmostEqual(invoice_line.price_unit, 60.00)
        self.assertAlmostEqual(invoice_line.discount, 0.00)

    def test_09_account_invoice_fixed_pricelist_without_discount_secondary_currency(
        self,
    ):
        self.env.user.write({"groups_id": [Command.link(self.group_discount.id)]})
        self.invoice.pricelist_id = self.sale_pricelist_fixed_wo_disc_euros.id
        self.invoice.button_update_prices_from_pricelist()
        invoice_line = self.invoice.invoice_line_ids[:1]
        self.assertAlmostEqual(invoice_line.price_unit, 60.00, places=self._dp)
        self.assertAlmostEqual(invoice_line.discount, 0)

    def test_10_check_currency(self):
        with self.assertRaises(UserError):
            self.invoice.write(
                {"pricelist_id": self.sale_pricelist_with_discount_in_euros.id}
            )
            self.invoice.write({"currency_id": self.usd_currency.id})

    def test_11_account_move_line_without_product(self):
        self.invoice.invoice_line_ids[:1].product_id = False
        self.invoice.button_update_prices_from_pricelist()
        invoice_line = self.invoice.invoice_line_ids[:1]
        self.assertAlmostEqual(invoice_line.price_unit, 0.00)
        self.assertAlmostEqual(invoice_line.discount, 0.00)

    def test_11b_line_without_product_keeps_price_on_quantity_change(self):
        invoice_line = self.invoice.invoice_line_ids[:1]
        invoice_line.write({"product_id": False, "price_unit": 500.0})
        invoice_line.quantity = 3.0
        self.assertAlmostEqual(invoice_line.price_unit, 500.0)
        self.assertAlmostEqual(invoice_line.price_subtotal, 1500.0)

    def test_12_account_invoice_without_pricelist(self):
        self.env.user.write({"groups_id": [Command.link(self.group_discount.id)]})
        self.invoice.pricelist_id = self.sale_pricelist2.id
        self.invoice.invoice_line_ids[:1].quantity = 0.0
        self.invoice.invoice_line_ids[:1].quantity = 1.0
        self.assertAlmostEqual(self.invoice.invoice_line_ids[:1].discount, 0.0)
        self.invoice.pricelist_id = False
        self.invoice.invoice_line_ids[:1].quantity = 0.0
        self.invoice.invoice_line_ids[:1].quantity = 1.0
        self.assertAlmostEqual(self.invoice.invoice_line_ids[:1].discount, 0.0)

    def test_13_account_invoice_pricelist_with_discount(self):
        self.invoice_combo.button_update_prices_from_pricelist()
        invoice_line = self.invoice.invoice_line_ids[:1]
        self.assertAlmostEqual(invoice_line.price_unit, 100.00)
        self.assertAlmostEqual(invoice_line.discount, 0.00)

    def test_14_calculate_discount(self):
        self.env.user.write({"groups_id": [Command.link(self.group_discount.id)]})
        self.product.write({"list_price": 0.00})
        self.invoice.pricelist_id = self.sale_pricelist3.id
        self.invoice.invoice_line_ids[0].quantity = 0.0
        self.invoice.invoice_line_ids[0].quantity = 1.0
        self.assertAlmostEqual(self.invoice.invoice_line_ids[0].discount, 0.0)
        self.product.write({"list_price": 100.00})
        self.invoice.pricelist_id = self.sale_pricelist4.id
        self.invoice.invoice_line_ids[0].quantity = 0.0
        self.invoice.invoice_line_ids[0].quantity = 1.0
        self.assertAlmostEqual(self.invoice.invoice_line_ids[0].discount, 0)

    def test_15_down_payment_line_price_unit(self):
        """The Down Payment lines keep the amount paid in advance.

        The Down Payment lines have no Product (the amount is informed in the
        'sale.advance.payment.inv' wizard), so a Pricelist can not price them:
        recomputing their Price Unit resets the amount to 0 and the deduction
        of the advance on the Invoice is lost.  Any write on the `quantity` of
        the lines triggers that recompute, e.g. the negation made by
        `account.move.action_switch_move_type` when the Invoice of the Sale
        Order, deducting the Down Payments, gets a negative total.
        """
        product = self.env["product.product"].search(
            [
                ("sale_ok", "=", True),
                ("type", "in", ("consu", "service")),
                ("invoice_policy", "=", "order"),
                ("taxes_id", "=", False),
                ("list_price", ">", 0),
            ],
            limit=1,
        )
        # The Partner of the fixture has a Pricelist, which is required to get
        # a Pricelist on the Invoice: it can not be searched because
        # `property_product_pricelist` is not a stored field.
        partner = self.partner
        sale_order = self.env["sale.order"].create(
            {
                "partner_id": partner.id,
                "order_line": [
                    Command.create({"product_id": product.id, "product_uom_qty": 1.0})
                ],
            }
        )
        sale_order.action_confirm()
        # Advance bigger than the amount left to invoice (the whole order here),
        # so the Invoice of the Sale Order gets a negative total and is switched
        # to a refund: the only case where the Down Payments deduction changes
        # the type of the document (see `sale.order._create_invoices`).
        advance_amount = sale_order.amount_total * 2
        advance = (
            self.env["sale.advance.payment.inv"]
            .with_context(active_ids=sale_order.ids, active_model="sale.order")
            .create(
                {
                    "advance_payment_method": "fixed",
                    "fixed_amount": advance_amount,
                }
            )
        )
        advance.create_invoices()
        sale_order.invoice_ids.action_post()

        invoice = sale_order._create_invoices(final=True)
        self.assertEqual(invoice.move_type, "out_refund")
        down_payment_line = invoice.invoice_line_ids.filtered("is_downpayment")
        self.assertEqual(down_payment_line.price_unit, advance_amount)
        self.assertAlmostEqual(
            invoice.amount_total,
            advance_amount - sale_order.amount_total,
            places=self._dp,
        )

    def test_16_down_payment_line_price_unit_on_update_prices(self):
        """`button_update_prices_from_pricelist` must spare the Down Payment.

        The Down Payment lines have no Product, so the Pricelist can not price
        them: recomputing their Price Unit resets the amount to 0, and the
        amount paid in advance is lost from any draft Invoice with a Pricelist
        as soon as the button is pressed.
        """
        down_payment_line = self.invoice.invoice_line_ids.create(
            {
                "move_id": self.invoice.id,
                "name": "Down Payment",
                "quantity": 1.0,
                "price_unit": 50.00,
                "is_downpayment": True,
            }
        )
        # The Pricelist comes from the Partner (`_compute_pricelist_id`), which
        # resolves to the company's default Pricelist in this fixture: set the
        # one with a price for the Product as the other tests do.
        self.invoice.pricelist_id = self.sale_pricelist.id
        self.invoice.button_update_prices_from_pricelist()
        # The Pricelist does price the lines with a Product...
        product_line = self.invoice.invoice_line_ids.filtered("product_id")[:1]
        self.assertEqual(product_line.price_unit, 60.00)
        # ... and leaves the Down Payment line as it is.
        self.assertEqual(down_payment_line.price_unit, 50.00)

    def test_switch_invoice_into_refund_credit_note(self):
        self.invoice.pricelist_id = self.sale_pricelist_with_discount.id
        self.invoice.invoice_line_ids.write({"price_unit": -100.00})
        self.invoice.action_switch_move_type()
        self.assertEqual(self.invoice.move_type, "out_refund")
        self.assertEqual(self.invoice.invoice_line_ids[0].price_unit, -100.00)
        self.assertEqual(self.invoice.amount_total, 230.00)
