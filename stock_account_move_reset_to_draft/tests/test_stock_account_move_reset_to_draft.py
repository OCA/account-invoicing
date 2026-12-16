# Copyright 2024 Tecnativa - Víctor Martínez
# Copyright 2025 Quartile (https://www.quartile.co)
# License AGPL-3 - See https://www.gnu.org/licenses/agpl-3.0.html

from unittest.mock import patch

from odoo import Command, fields
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestStockAccountMoveResetToDraft(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.category = cls.env["product.category"].create(
            {"name": "Test product", "property_cost_method": "average"}
        )
        cls.product = cls.env["product.product"].create(
            {"name": "Test product", "categ_id": cls.category.id, "is_storable": True}
        )
        cls.partner = cls.env["res.partner"].create({"name": "Test partner"})

    def create_and_confirm_order(self, price=10, qty=1, uom=None, currency=None):
        order = self.env["purchase.order"].create(
            {
                "partner_id": self.partner.id,
                "currency_id": (currency or self.env.company.currency_id).id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": self.product.id,
                            "product_uom_id": (uom or self.product.uom_id).id,
                            "product_qty": qty,
                            "price_unit": price,
                            "tax_ids": False,
                        }
                    )
                ],
            }
        )
        order.button_confirm()
        return order

    def process_picking(self, picking, qty_done=None):
        for move in picking.move_ids:
            move.quantity = qty_done if qty_done is not None else move.product_uom_qty
        result = picking.button_validate()
        if result is not True:
            self.env[result["res_model"]].with_context(**result["context"]).create(
                {}
            ).process()
        self.assertEqual(picking.state, "done")

    def create_and_post_invoice(self, order, price=10, qty=1):
        action = order.action_create_invoice()
        invoice = self.env[action["res_model"]].browse(action["res_id"])
        invoice.invoice_date = order.date_approve
        invoice.invoice_line_ids.write({"quantity": qty, "price_unit": price})
        invoice.action_post()
        self.assertEqual(invoice.state, "posted")
        return invoice

    @mute_logger("odoo.models.unlink")
    def test_bill_reset_revalues_receipt(self):
        order = self.create_and_confirm_order()
        self.process_picking(order.picking_ids)
        stock_move = order.picking_ids.move_ids
        self.assertEqual(stock_move.value, 10)

        invoice = self.create_and_post_invoice(order, price=12)
        self.assertEqual(stock_move.value, 12)
        self.assertTrue(invoice.show_reset_to_draft_button)

        invoice.button_draft()
        self.assertEqual(invoice.state, "draft")
        self.assertEqual(stock_move.value, 10)

        invoice.action_post()
        self.assertEqual(stock_move.value, 12)
        invoice.button_draft()
        invoice.invoice_line_ids.price_unit = 10
        invoice.action_post()
        self.assertEqual(stock_move.value, 10)

    def test_fifo_bill_reset_revalues_receipt(self):
        self.category.property_cost_method = "fifo"
        order = self.create_and_confirm_order()
        self.process_picking(order.picking_ids)
        stock_move = order.picking_ids.move_ids
        invoice = self.create_and_post_invoice(order, price=12)
        self.assertEqual(stock_move.value, 12)

        invoice.button_draft()
        self.assertEqual(invoice.state, "draft")
        self.assertEqual(stock_move.value, 10)

    @mute_logger("odoo.models.unlink")
    def test_split_receipt_and_multiple_bills(self):
        order = self.create_and_confirm_order(qty=2)
        first_picking = order.picking_ids
        self.process_picking(first_picking, qty_done=1)
        second_picking = order.picking_ids - first_picking
        self.process_picking(second_picking)
        stock_moves = order.picking_ids.move_ids
        self.assertEqual(sum(stock_moves.mapped("value")), 20)

        first_bill = self.create_and_post_invoice(order, price=12, qty=2)
        self.assertEqual(sum(stock_moves.mapped("value")), 24)
        first_bill.button_draft()
        self.assertEqual(sum(stock_moves.mapped("value")), 20)

        first_bill.invoice_line_ids.write({"quantity": 1, "price_unit": 15})
        first_bill.action_post()
        self.assertEqual(sum(stock_moves.mapped("value")), 25)
        second_bill = self.create_and_post_invoice(order, price=8, qty=1)
        self.assertEqual(sum(stock_moves.mapped("value")), 23)
        first_bill.button_draft()
        self.assertEqual(first_bill.state, "draft")
        self.assertEqual(sum(stock_moves.mapped("value")), 18)
        self.assertEqual(second_bill.state, "posted")

    @mute_logger("odoo.models.unlink")
    def test_consumed_receipt_cannot_be_revalued(self):
        order = self.create_and_confirm_order()
        self.process_picking(order.picking_ids)
        stock_move = order.picking_ids.move_ids
        invoice = self.create_and_post_invoice(order, price=12)

        delivery = self.env["stock.move"].create(
            {
                "product_id": self.product.id,
                "product_uom": self.product.uom_id.id,
                "product_uom_qty": 1,
                "picked": True,
                "location_id": self.env.ref("stock.stock_location_stock").id,
                "location_dest_id": self.env.ref("stock.stock_location_customers").id,
            }
        )
        delivery._action_confirm()
        delivery.quantity = 1
        delivery._action_done()
        self.assertEqual(stock_move.remaining_qty, 0)

        with self.assertRaisesRegex(UserError, "already been.*consumed"):
            invoice.button_draft()
        self.assertEqual(invoice.state, "posted")
        self.assertEqual(stock_move.value, 12)

    def _create_pack_receipt_and_bill(self):
        pack = self.env["uom.uom"].create(
            {
                "name": "Pack of two",
                "relative_factor": 2,
                "relative_uom_id": self.product.uom_id.id,
            }
        )
        order = self.create_and_confirm_order(price=20, qty=1, uom=pack)
        # Receipts may use a unit different from the product's base unit.
        order.picking_ids.move_ids.write({"product_uom": pack.id, "product_uom_qty": 1})
        self.process_picking(order.picking_ids)
        move = order.picking_ids.move_ids
        self.assertEqual(move.quantity, 1)
        self.assertEqual(move._get_valued_qty(), 2)
        bill = self.create_and_post_invoice(order, price=24)
        self.assertEqual(move.value, 24)
        return move, bill

    def test_pack_receipt_can_reset_while_unconsumed(self):
        move, bill = self._create_pack_receipt_and_bill()
        self.assertEqual(move.remaining_qty, 2)
        bill.button_draft()
        self.assertEqual(bill.state, "draft")
        self.assertEqual(move.value, 20)

    def test_pack_receipt_cannot_reset_after_partial_consumption(self):
        self.category.property_cost_method = "fifo"
        move, bill = self._create_pack_receipt_and_bill()
        delivery = self.env["stock.move"].create(
            {
                "product_id": self.product.id,
                "product_uom": self.product.uom_id.id,
                "product_uom_qty": 1,
                "picked": True,
                "location_id": move.location_dest_id.id,
                "location_dest_id": self.env.ref("stock.stock_location_customers").id,
            }
        )
        delivery._action_confirm()
        delivery.quantity = 1
        delivery._action_done()
        self.assertEqual(move.remaining_qty, 1)
        self.assertEqual(delivery.value, 12)
        with self.assertRaisesRegex(UserError, "already been.*consumed"):
            bill.button_draft()
        self.assertEqual(bill.state, "posted")
        self.assertEqual(move.value, 24)
        self.assertEqual(delivery.value, 12)

    def test_returned_receipt_cannot_be_revalued(self):
        move, bill = self._create_pack_receipt_and_bill()
        returned = self.env["stock.move"].create(
            {
                "product_id": self.product.id,
                "product_uom": self.product.uom_id.id,
                "product_uom_qty": 1,
                "picked": True,
                "location_id": move.location_dest_id.id,
                "location_dest_id": move.location_id.id,
                "origin_returned_move_id": move.id,
            }
        )
        returned._action_confirm()
        returned.quantity = 1
        returned._action_done()
        self.assertEqual(move.remaining_qty, 1)
        before = returned.value
        with self.assertRaisesRegex(UserError, "already been.*consumed"):
            bill.button_draft()
        self.assertEqual(bill.state, "posted")
        self.assertEqual(move.value, 24)
        self.assertEqual(returned.value, before)

    def test_reset_rolls_back_after_valuation_error(self):
        order = self.create_and_confirm_order()
        self.process_picking(order.picking_ids)
        move = order.picking_ids.move_ids
        bill = self.create_and_post_invoice(order, price=12)
        original = type(move)._set_value
        before_cost = self.product.standard_price

        def fail_after_valuation(moves, *args, **kwargs):
            original(moves, *args, **kwargs)
            self.assertEqual(move.value, 10)
            raise RuntimeError("Test failure after valuation")

        with patch.object(type(move), "_set_value", fail_after_valuation):
            with self.assertRaisesRegex(RuntimeError, "Test failure after valuation"):
                bill.button_draft()
        self.assertEqual(bill.state, "posted")
        self.assertEqual(move.value, 12)
        self.assertEqual(self.product.standard_price, before_cost)

    def test_multiple_bill_lines_preserve_unrelated_receipt(self):
        unrelated_order = self.create_and_confirm_order(price=7)
        self.process_picking(unrelated_order.picking_ids)
        unrelated_bill = self.create_and_post_invoice(unrelated_order, price=9)
        unrelated_move = unrelated_order.picking_ids.move_ids
        order = self.env["purchase.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": self.product.id,
                            "product_qty": 1,
                            "price_unit": price,
                            "tax_ids": False,
                        }
                    )
                    for price in (10, 20)
                ],
            }
        )
        order.button_confirm()
        self.process_picking(order.picking_ids)
        action = order.action_create_invoice()
        bill = self.env["account.move"].browse(action["res_id"])
        bill.invoice_date = order.date_approve
        self.assertEqual(len(bill.invoice_line_ids), 2)
        for line in bill.invoice_line_ids:
            line.price_unit += 2
        bill.action_post()
        self.assertEqual(sum(order.picking_ids.move_ids.mapped("value")), 34)
        bill.button_draft()
        self.assertEqual(bill.state, "draft")
        for move in order.picking_ids.move_ids:
            self.assertEqual(move.value, move.purchase_line_id.price_unit)
        self.assertEqual(unrelated_move.value, 9)
        self.assertEqual(unrelated_bill.state, "posted")

    def test_foreign_currency_rounding_on_reset(self):
        company_currency = self.env.company.currency_id
        foreign = self.env.ref("base.EUR")
        if foreign == company_currency:
            foreign = self.env.ref("base.USD")
        foreign.active = True
        today = fields.Date.today()
        currencies = foreign | company_currency
        self.env["res.currency.rate"].search(
            [
                ("currency_id", "in", currencies.ids),
                ("company_id", "=", self.env.company.id),
                ("name", "=", today),
            ]
        ).unlink()
        self.env["res.currency.rate"].create(
            [
                {
                    "currency_id": currency.id,
                    "company_id": self.env.company.id,
                    "name": today,
                    "rate": rate,
                }
                for currency, rate in ((company_currency, 1), (foreign, 2))
            ]
        )
        order = self.create_and_confirm_order(price=10.01, qty=3, currency=foreign)
        self.process_picking(order.picking_ids)
        move = order.picking_ids.move_ids
        self.assertEqual(company_currency.round(move.value), 15.02)
        bill = self.create_and_post_invoice(order, price=12.01, qty=3)
        self.assertEqual(company_currency.round(move.value), 18.02)
        bill.button_draft()
        self.assertEqual(company_currency.round(move.value), 15.02)
        bill.action_post()
        bill.button_draft()
        self.assertEqual(company_currency.round(move.value), 15.02)
