# Copyright 2025 BCIM - Jacques-Etienne Baudoux <je@bcim.be>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from unittest.mock import patch

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account_payment.tests.common import AccountPaymentCommon


@tagged("post_install", "-at_install")
class TestReference(AccountPaymentCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.product"].create(
            {
                "name": "test product",
                "list_price": 100,
                "invoice_policy": "order",
                "taxes_id": False,
            }
        )
        cls.sale_order = cls.env["sale.order"].create(
            {
                "partner_id": cls.partner.id,
                "require_payment": True,
                "prepayment_percent": 0.3,
                "order_line": [
                    Command.create({"product_id": cls.product.id, "product_uom_qty": 1})
                ],
            }
        )
        # Without outstanding account, the invoice stays open ("in payment") until
        # the reconciliation of the statement of the payment provider
        cls.provider.journal_id.inbound_payment_method_line_ids.payment_account_id = (
            False
        )

    def setUp(self):
        super().setUp()
        self.startPatcher(
            patch.object(
                self.env.registry["account.move"],
                "_get_invoice_in_payment_state",
                lambda move: "in_payment",
            )
        )

    def _set_automatic_invoice(self, value):
        params = self.env["ir.config_parameter"].sudo()
        params.set_param("sale.automatic_invoice", value)

    def _enable_manual_capture(self):
        provider_class = self.env.registry["payment.provider"]
        compute = provider_class._compute_feature_support_fields

        def _compute_feature_support_fields(providers):
            compute(providers)
            providers.update({"support_manual_capture": "partial"})

        self.startPatcher(
            patch.object(
                provider_class,
                "_compute_feature_support_fields",
                _compute_feature_support_fields,
            )
        )
        self.provider.invalidate_recordset(["support_manual_capture"])

    def _pay_order(self, reference, amount, state="done"):
        tx = self._create_transaction(
            flow="direct",
            state=state,
            sale_order_ids=[self.sale_order.id],
            reference=reference,
            amount=amount,
            currency_id=self.sale_order.currency_id.id,
        )
        tx._post_process()
        return tx

    def _pay_invoice(self, invoice, state="done", **values):
        """Pay from the portal, with the reference computed by Odoo"""
        invoice_ids = [Command.set(invoice.ids)]
        values.setdefault(
            "reference",
            self.env["payment.transaction"]._compute_reference(
                self.provider.code, invoice_ids=invoice_ids
            ),
        )
        tx = self._create_transaction(
            flow="direct",
            state=state,
            invoice_ids=invoice_ids,
            amount=invoice.amount_total,
            currency_id=invoice.currency_id.id,
            **values,
        )
        tx._post_process()
        return tx

    def _create_posted_invoice(self):
        self.sale_order.action_confirm()
        invoice = self.sale_order._create_invoices()
        invoice.action_post()
        return invoice

    def assertReference(self, invoice, reference):
        self.assertEqual(invoice.state, "posted")
        self.assertEqual(invoice.payment_reference, reference)
        term_line = invoice.line_ids.filtered(
            lambda line: line.display_type == "payment_term"
        )
        self.assertEqual(term_line.name, reference)

    def test_transaction_done(self):
        self._set_automatic_invoice("True")
        tx = self._pay_order("TESTREF001", 100)
        self.assertEqual(self.sale_order.state, "sale")
        self.assertEqual(tx.invoice_ids.payment_state, "in_payment")
        self.assertReference(tx.invoice_ids, "TESTREF001")

    def test_transaction_done_invoiced_later(self):
        self._set_automatic_invoice(False)
        self._pay_order("TESTREF001", 100)
        self.assertEqual(self.sale_order.state, "sale")
        invoice = self.sale_order._create_invoices()
        invoice.action_post()
        self.assertReference(invoice, "TESTREF001")

    def test_transaction_authorized(self):
        self._enable_manual_capture()
        tx = self._pay_order("TESTREF001", 100, state="authorized")
        self.assertEqual(self.sale_order.state, "sale")
        invoice = self.sale_order._create_invoices()
        invoice.action_post()
        self.assertReference(invoice, "TESTREF001")
        tx._set_done()
        tx._post_process()
        self.assertReference(invoice, "TESTREF001")

    def test_transaction_pending(self):
        self._pay_order("TESTREF001", 100, state="pending")
        self.assertEqual(self.sale_order.state, "sent")
        invoice = self._create_posted_invoice()
        self.assertReference(invoice, invoice.name)

    def test_down_payment(self):
        self._set_automatic_invoice("True")
        tx = self._pay_order("DOWN", 30)
        down_payment = tx.invoice_ids
        self.assertEqual(down_payment.amount_total, 30)
        self.assertReference(down_payment, "DOWN")
        invoice = self.sale_order._create_invoices(final=True)
        invoice.action_post()
        self.assertEqual(invoice.amount_total, 70)
        # Odoo links the transaction to the final invoice too
        self.assertEqual(invoice.transaction_ids, tx)
        self.assertReference(invoice, invoice.name)
        self.assertReference(down_payment, "DOWN")

    def test_down_payment_and_balance_paid_online(self):
        self._set_automatic_invoice("True")
        down_payment = self._pay_order("DOWN", 30).invoice_ids
        invoice = self._pay_order("BALANCE", 70).invoice_ids
        self.assertReference(down_payment, "DOWN")
        self.assertReference(invoice, "BALANCE")

    def test_down_payment_authorized(self):
        """The capture doesn't set the reference on the final invoice"""
        self._enable_manual_capture()
        tx = self._pay_order("DOWN", 30, state="authorized")
        down_payment = self.sale_order.with_context(
            downpayment_fixed_amount=30
        )._generate_downpayment_invoices()
        down_payment.action_post()
        invoice = self.sale_order._create_invoices(final=True)
        invoice.action_post()
        self.assertEqual(tx.invoice_ids, down_payment + invoice)
        self._set_automatic_invoice(False)
        tx._set_done()
        tx._post_process()
        self.assertReference(down_payment, "DOWN")
        self.assertReference(invoice, invoice.name)

    def test_partial_invoices(self):
        """One transaction pays several invoices"""
        self._set_automatic_invoice(False)
        self.sale_order.order_line.product_uom_qty = 2
        self._pay_order("TESTREF001", 200)
        self.product.invoice_policy = "delivery"
        invoices = self.env["account.move"]
        for qty in (1, 2):
            self.sale_order.order_line.qty_delivered = qty
            invoice = self.sale_order._create_invoices()
            invoice.action_post()
            invoices += invoice
        self.assertEqual(invoices.mapped("amount_total"), [100, 100])
        for invoice in invoices:
            self.assertReference(invoice, "TESTREF001")

    def test_portal_second_attempt(self):
        invoice = self._create_posted_invoice()
        self._pay_invoice(invoice, state="cancel")
        self.assertReference(invoice, invoice.name)
        tx = self._pay_invoice(invoice)
        self.assertEqual(tx.reference, f"{invoice.name}-1")
        self.assertReference(invoice, tx.reference)

    def test_portal_first_attempt(self):
        """The invoice is found on its number: keep the communication"""
        self.company_data["default_journal_sale"].invoice_reference_type = "partner"
        invoice = self._create_posted_invoice()
        communication = invoice.payment_reference
        self.assertNotEqual(communication, invoice.name)
        tx = self._pay_invoice(invoice)
        self.assertEqual(tx.reference, invoice.name)
        self.assertReference(invoice, communication)

    def test_portal_manual_reference(self):
        invoice = self._create_posted_invoice()
        invoice.payment_reference = "MANUAL"
        self._pay_invoice(invoice, reference="TESTREF001")
        self.assertReference(invoice, "MANUAL")

    def test_portal_hashed_invoice(self):
        self.company_data["default_journal_sale"].restrict_mode_hash_table = True
        invoice = self._create_posted_invoice()
        self.assertTrue(invoice.inalterable_hash)
        self._pay_invoice(invoice, reference="TESTREF001")
        self.assertReference(invoice, invoice.name)

    def test_journal_without_communication(self):
        self.company_data["default_journal_sale"].invoice_reference_type = "none"
        self._set_automatic_invoice("True")
        tx = self._pay_order("TESTREF001", 100)
        self.assertReference(tx.invoice_ids, "TESTREF001")
