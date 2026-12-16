# © 2017 Creu Blanca
# Copyright 2022 - Moduon
# License AGPL-3.0 or later (https://www.gnuorg/licenses/agpl.html).

from unittest.mock import patch

from lxml import etree

from odoo.exceptions import UserError
from odoo.tests import Form, common
from odoo.tools.safe_eval import safe_eval

from odoo.addons.account.models.account_move import AccountMove


class TestSelfInvoice(common.TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.accountant = cls.env["res.users"].create(
            {
                "name": "Accountant",
                "login": "accountant-self-invoice",
                "group_ids": [
                    (6, 0, [cls.env.ref("account.group_account_invoice").id])
                ],
            }
        )

    def setUp(self):
        super().setUp()
        self.user = self.env.ref("base.user_admin")
        self.partner = self.env["res.partner"].create(
            {"name": "Partner", "supplier_rank": 1}
        )
        self.child_partner = self.env["res.partner"].create(
            {
                "name": "Partner",
                "parent_id": self.partner.id,
            }
        )
        self.simple_partner = self.env["res.partner"].create(
            {"name": "Partner", "supplier_rank": 1}
        )
        main_company = self.env.ref("base.main_company")
        main_company.self_invoice_prefix = "MC"
        main_company.external_report_layout_id = self.env.ref(
            "web.report_layout_standard"
        ).view_id
        self.invoice = self.env["account.move"].create(
            {
                "company_id": main_company.id,
                "partner_id": self.simple_partner.id,
                "move_type": "in_invoice",
                "invoice_date": "2016-03-12",
            }
        )
        self.refund = self.env["account.move"].create(
            {
                "company_id": main_company.id,
                "partner_id": self.simple_partner.id,
                "move_type": "in_refund",
                "invoice_date": "2016-03-12",
            }
        )
        product = self.env["product.product"].create({"name": "Lemonade"})
        account = self.env["account.account"].create(
            {
                "company_ids": main_company.ids,
                "name": "Testing Product account",
                "code": "test.product",
                "account_type": "income",
            }
        )
        self.env["account.move.line"].create(
            {
                "move_id": self.invoice.id,
                "product_id": product.id,
                "quantity": 1,
                "account_id": account.id,
                "name": "Test product",
                # "price_unit": 20,
            }
        )
        self.env["account.move.line"].create(
            {
                "move_id": self.refund.id,
                "product_id": product.id,
                "quantity": 1,
                "account_id": account.id,
                "name": "Test product",
                # "price_unit": 20,
            }
        )

    def test_check_set_self_invoice(self):
        self.assertFalse(self.partner.self_invoice)
        self.assertFalse(self.partner.self_invoice_report_footer)
        with Form(self.partner) as f:
            f.self_invoice = True
        self.assertFalse(self.partner.self_invoice_sequence_id)
        self.assertTrue(self.partner.self_invoice_report_footer)
        self.invoice.partner_id = self.partner
        self.invoice._onchange_partner_id()
        self.invoice.action_post()
        self.assertTrue(self.partner.self_invoice_sequence_id)
        self.assertRegex(self.invoice.ref, r"/INV/")
        self.assertFalse(self.partner.self_invoice_refund_sequence_id)

    def test_check_set_self_invoice_refund(self):
        self.assertFalse(self.partner.self_invoice)
        with Form(self.partner) as f:
            f.self_invoice = True
        self.assertFalse(self.partner.self_invoice_sequence_id)
        self.refund.partner_id = self.partner
        self.refund._onchange_partner_id()
        self.refund.action_post()
        self.assertFalse(self.partner.self_invoice_sequence_id)
        self.assertRegex(self.refund.ref, r"/RINV/")
        self.assertTrue(self.partner.self_invoice_refund_sequence_id)

    def test_none_self_invoice(self):
        self.assertFalse(self.invoice.self_invoice_number)
        self.invoice.action_post()
        self.assertFalse(self.invoice.self_invoice_number)

    def test_self_invoice(self):
        with Form(self.partner) as f:
            f.self_invoice = True
        self.assertFalse(self.simple_partner.self_invoice)
        self.assertFalse(self.invoice.can_self_invoice)
        self.invoice.partner_id = self.partner
        self.invoice._onchange_partner_id()
        self.assertTrue(self.invoice.can_self_invoice)
        self.assertTrue(self.invoice.set_self_invoice)
        self.invoice.invoice_date = None
        self.invoice.with_user(self.user.id).action_post()
        self.assertTrue(self.invoice.invoice_date)
        self.assertTrue(self.invoice.self_invoice_number)

    def test_self_invoice_child(self):
        with Form(self.partner) as f:
            f.self_invoice = True
        self.assertFalse(self.simple_partner.self_invoice)
        self.assertFalse(self.invoice.can_self_invoice)
        self.invoice.partner_id = self.child_partner
        self.invoice._onchange_partner_id()
        self.assertTrue(self.invoice.can_self_invoice)
        self.assertTrue(self.invoice.set_self_invoice)
        self.invoice.invoice_date = None
        self.invoice.with_user(self.user.id).action_post()
        self.assertTrue(self.invoice.invoice_date)
        self.assertTrue(self.invoice.self_invoice_number)

    def _prepare_sendable_self_invoice(self):
        with Form(self.partner) as f:
            f.self_invoice = True
        self.invoice.partner_id = self.partner
        self.invoice._onchange_partner_id()
        self.invoice.invoice_line_ids.price_unit = 20
        return self.invoice

    def _check_sendable(self, move):
        self.env["account.move.send"].with_user(
            self.accountant
        )._check_move_constraints(move.with_user(self.accountant))

    def test_send_draft_self_invoice(self):
        move = self._prepare_sendable_self_invoice()
        self.assertEqual(move.state, "draft")
        self._check_sendable(move)

    def test_send_posted_self_invoice(self):
        move = self._prepare_sendable_self_invoice()
        move.action_post()
        self.assertTrue(move.self_invoice_number)
        self._check_sendable(move)

    def test_send_regular_vendor_bill_still_blocked(self):
        self.assertFalse(self.invoice.set_self_invoice)
        with self.assertRaises(UserError):
            self._check_sendable(self.invoice)

    def test_send_button_visible_after_sent(self):
        """Self-bills can be sent again after the draft was already sent."""
        move = self._prepare_sendable_self_invoice()
        move.is_move_sent = True  # Draft sent to the supplier for review
        move.action_post()
        arch = move.get_view(self.env.ref("account.view_move_form").id)["arch"]
        button = etree.fromstring(arch).xpath(
            "//button[@name='action_invoice_sent']"
            "[contains(@invisible, 'set_self_invoice')]"
        )
        self.assertEqual(len(button), 1)
        with Form(move) as form:
            hidden = safe_eval(button[0].get("invisible"), form._get_eval_context())
        self.assertFalse(hidden)

    def _self_bill(self, move):
        """Make the move a self-bill to a supplier with email."""
        with Form(self.partner) as f:
            f.email = "partner@example.com"
            f.self_invoice = True
        move.partner_id = self.partner
        move._onchange_partner_id()
        move.invoice_line_ids.price_unit = 20
        return move

    def _batch_wizard(self, moves):
        return (
            self.env["account.move.send.batch.wizard"]
            .with_context(active_model="account.move", active_ids=moves.ids)
            .create({})
        )

    def test_send_self_bills_in_batch(self):
        """Posted self-bills and self-refunds are sent together."""
        moves = self._self_bill(self.invoice) | self._self_bill(self.refund)
        moves.action_post()
        wizard = self._batch_wizard(moves)
        self.assertNotIn(
            "danger", [alert["level"] for alert in (wizard.alerts or {}).values()]
        )
        wizard.action_send_and_print()
        self.assertTrue(all(moves.mapped("is_being_sent")))
        with self.enter_registry_test_mode():
            self.env.ref("account.ir_cron_account_move_send").method_direct_trigger()
        for move in moves:
            self.assertFalse(move.is_being_sent)
            self.assertTrue(move.is_move_sent)
            self.assertTrue(move.invoice_pdf_report_id)
            self.assertIn(
                "Self-Bill Invoice", move.message_ids.filtered("subject")[:1].subject
            )

    def test_send_unposted_self_bills_in_batch(self):
        """The cron only sends posted moves: unposted self-bills are blocked."""
        moves = self._self_bill(self.invoice) | self._self_bill(self.refund)
        self.invoice.action_post()
        wizard = self._batch_wizard(moves)
        alert = wizard.alerts["account_invoice_supplier_self_invoice_unposted"]
        self.assertEqual(alert["level"], "danger")
        with self.assertRaises(UserError):
            wizard.action_send_and_print()
        self.assertFalse(any(moves.mapped("is_being_sent")))

    def test_send_regular_vendor_bill_in_batch(self):
        """A selection with a regular vendor bill is still blocked."""
        moves = self._self_bill(self.invoice) | self.refund
        moves.action_post()
        with self.assertRaises(UserError):
            moves.action_send_and_print()

    def test_self_bill_mail_template(self):
        """The self-bill template only replaces the generic invoice one."""
        move = self._self_bill(self.invoice)
        move.action_post()
        template = self.env.ref(
            "account_invoice_supplier_self_invoice.email_template_self_invoice"
        )
        self.assertEqual(move._get_mail_template(), template)
        # Another module chose another template, as account_invoice_send_template
        chosen = template.copy()
        with patch.object(AccountMove, "_get_mail_template", return_value=chosen):
            self.assertEqual(move._get_mail_template(), chosen)
