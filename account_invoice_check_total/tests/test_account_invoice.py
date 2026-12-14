# Copyright 2016 Acsone SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import Form, TransactionCase

from ..models.account_move import GROUP_AICT


class TestAccountInvoice(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.account_move = cls.env["account.move"]
        # Add current user to group: group_supplier_inv_check_total
        cls.env.ref(GROUP_AICT).write({"users": [(4, cls.env.user.id)]})
        # create a vendor bill
        invoice_form = Form(
            cls.account_move.with_context(default_move_type="in_invoice")
        )
        invoice_form.partner_id = cls.env["res.partner"].create(
            {"name": "test partner"}
        )
        invoice_form.check_total = 1.19
        with invoice_form.invoice_line_ids.new() as line_form:
            line_form.name = "Test invoice line"
            line_form.price_unit = 2.99
            line_form.tax_ids.clear()
        cls.invoice = invoice_form.save()

    def test_post(self):
        # wrong check_total rise a ValidationError
        self.assertAlmostEqual(self.invoice.check_total, 1.19)
        self.assertAlmostEqual(self.invoice.check_total_display_difference, -1.80)
        with self.assertRaises(ValidationError):
            self.invoice.action_post()

    def test_batch_confirmation_checks_total(self):
        self.invoice.invoice_date = fields.Date.context_today(self.invoice)
        valid_invoice = self.invoice.copy(
            {
                "check_total": self.invoice.amount_total,
                "invoice_date": self.invoice.invoice_date,
            }
        )
        invoices = valid_invoice | self.invoice
        wizard = (
            self.env["validate.account.move"]
            .with_context(active_model="account.move", active_ids=invoices.ids)
            .create({})
        )

        self.assertEqual(wizard.move_ids, invoices)
        with self.assertRaises(ValidationError):
            wizard.validate_move()
        self.assertEqual(invoices.mapped("state"), ["draft", "draft"])

        self.invoice.invoice_line_ids.price_unit = self.invoice.check_total
        wizard.validate_move()
        self.assertEqual(invoices.mapped("state"), ["posted", "posted"])
