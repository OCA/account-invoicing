#  Copyright 2022 Simone Rubino - TAKOBI
#  License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import Form, new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class DefaultAccountCommon(AccountTestInvoicingCommon):
    """Shared fixtures; subclasses set the direction of the invoices.

    Every test of ``DefaultAccountCases`` runs once for customer invoices and
    once for vendor bills.
    """

    _move_type = "out_invoice"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.is_sale = cls._move_type in ("out_invoice", "out_refund")
        cls.account_type = "income" if cls.is_sale else "expense"
        cls.tax_use = "sale" if cls.is_sale else "purchase"
        cls.default_field = (
            "property_account_income" if cls.is_sale else "property_account_expense"
        )
        cls.auto_update_field = (
            "auto_update_account_income"
            if cls.is_sale
            else "auto_update_account_expense"
        )
        cls.journal = cls.company_data[
            "default_journal_sale" if cls.is_sale else "default_journal_purchase"
        ]
        # A tax that only the partner's default account carries: if it lands on
        # the line, the taxes were computed from that account.
        cls.partner_account_tax = cls.env["account.tax"].create(
            {
                "name": "Partner default account tax",
                "amount": 7.0,
                "amount_type": "percent",
                "type_tax_use": cls.tax_use,
            }
        )
        cls.partner_account = cls._create_account(
            "PDA", "Partner default account", cls.partner_account_tax
        )
        cls.other_account = cls._create_account("OTH", "Other account")
        cls.frequent_account = cls._create_account("FRQ", "Frequent account")
        cls.partner = cls.env["res.partner"].create(
            {"name": "Default account partner", "is_company": True}
        )
        cls.product = cls.product_a
        cls.company_data_2 = cls.setup_other_company()

    @classmethod
    def _create_account(cls, code, name, taxes=None, company=None):
        company = company or cls.env.company
        return (
            cls.env["account.account"]
            .with_company(company)
            .create(
                {
                    "code": f"{code}{cls.account_type[:3].upper()}",
                    "name": name,
                    "account_type": cls.account_type,
                    "company_ids": [Command.set(company.ids)],
                    "tax_ids": [Command.set(taxes.ids if taxes else [])],
                }
            )
        )

    def _invoice_form(self, partner=None, user=None, company=None):
        move_model = self.env["account.move"]
        if user:
            move_model = move_model.with_user(user)
        if company:
            move_model = move_model.with_company(company)
        form = Form(move_model.with_context(default_move_type=self._move_type))
        form.partner_id = partner or self.partner
        form.invoice_date = "2026-01-01"
        return form

    def _create_invoice(self, product=None, partner=None, user=None, company=None):
        form = self._invoice_form(partner=partner, user=user, company=company)
        with form.invoice_line_ids.new() as line:
            if product:
                line.product_id = product
            else:
                line.name = "Line without product"
                line.price_unit = 100.0
        return form.save()

    def _set_partner_default(self, account, partner=None, company=None):
        partner = partner or self.partner
        if company:
            partner = partner.with_company(company)
        partner[self.default_field] = account

    def _get_partner_default(self, partner=None, company=None):
        partner = partner or self.partner
        if company:
            partner = partner.with_company(company)
        return partner[self.default_field]

    def _expected_taxes(self, account):
        return account.tax_ids.filtered(lambda t: t.type_tax_use == self.tax_use)


class DefaultAccountCases:
    """Cases run for both directions (see the two test modules)."""

    # Odoo only collects test methods defined on the class itself otherwise.
    allow_inherited_tests_method = True

    def _make_history(self, account, times=2):
        """Invoices of the partner booked on ``account``.

        Odoo 18 proposes, on a line without product, the account most used
        with the partner. This gives it something to propose.
        """
        for _i in range(times):
            self.env["account.move"].create(
                {
                    "move_type": self._move_type,
                    "partner_id": self.partner.id,
                    "invoice_date": "2026-01-01",
                    "invoice_line_ids": [
                        Command.create(
                            {
                                "name": "History",
                                "price_unit": 10.0,
                                "account_id": account.id,
                                "tax_ids": [Command.clear()],
                            }
                        )
                    ],
                }
            )
        self.env.cr.cache.pop("most_frequent_accounts_for_partner", None)

    def _orm_invoice(self, **line_vals):
        return self.env["account.move"].create(
            {
                "move_type": self._move_type,
                "partner_id": self.partner.id,
                "invoice_date": "2026-01-01",
                "invoice_line_ids": [
                    Command.create(
                        {"name": "Line without product", "price_unit": 100.0}
                        | line_vals
                    )
                ],
            }
        )

    # Partner default on lines without product

    def test_no_product_uses_partner_default(self):
        self._set_partner_default(self.partner_account)
        invoice = self._create_invoice()
        self.assertEqual(invoice.invoice_line_ids.account_id, self.partner_account)

    def test_no_product_orm_create_uses_partner_default(self):
        self._set_partner_default(self.partner_account)
        invoice = self._orm_invoice()
        self.assertEqual(invoice.invoice_line_ids.account_id, self.partner_account)

    def test_explicit_account_is_kept(self):
        self._set_partner_default(self.partner_account)
        invoice = self._orm_invoice(account_id=self.other_account.id)
        self.assertEqual(invoice.invoice_line_ids.account_id, self.other_account)

    def test_no_partner_default_is_stock_behaviour(self):
        """Without a partner default, the line gets what stock Odoo gives."""
        invoice = self._create_invoice()
        self.assertEqual(
            invoice.invoice_line_ids.account_id, self.journal.default_account_id
        )

    def test_child_contact_uses_commercial_partner_default(self):
        self._set_partner_default(self.partner_account)
        contact = self.env["res.partner"].create(
            {"name": "Invoice address", "parent_id": self.partner.id, "type": "invoice"}
        )
        invoice = self._create_invoice(partner=contact)
        self.assertEqual(invoice.invoice_line_ids.account_id, self.partner_account)

    # Taxes (what made OCA/account-invoicing#1987 fail)

    def test_taxes_follow_partner_default_account(self):
        self._set_partner_default(self.partner_account)
        invoice = self._create_invoice()
        line = invoice.invoice_line_ids
        self.assertEqual(line.account_id, self.partner_account)
        self.assertEqual(line.tax_ids, self._expected_taxes(self.partner_account))
        invoice.action_post()
        self.assertAlmostEqual(invoice.amount_untaxed, 100.0)
        self.assertAlmostEqual(invoice.amount_tax, 7.0)

    def test_taxes_follow_partner_default_account_orm_create(self):
        self._set_partner_default(self.partner_account)
        invoice = self._orm_invoice()
        line = invoice.invoice_line_ids
        self.assertEqual(line.tax_ids, self._expected_taxes(self.partner_account))
        self.assertAlmostEqual(invoice.amount_tax, 7.0)

    def test_explicit_taxes_are_kept(self):
        self._set_partner_default(self.partner_account)
        invoice = self._orm_invoice(tax_ids=[Command.clear()])
        self.assertFalse(invoice.invoice_line_ids.tax_ids)

    # Precedence: product account > partner default > most frequent account

    def test_product_account_wins(self):
        self._set_partner_default(self.partner_account)
        invoice = self._create_invoice(product=self.product)
        line = invoice.invoice_line_ids
        product_account = (
            self.product.property_account_income_id
            if self.is_sale
            else self.product.property_account_expense_id
        )
        self.assertTrue(product_account)
        self.assertNotEqual(product_account, self.partner_account)
        self.assertEqual(line.account_id, product_account)

    def test_most_frequent_account_without_partner_default(self):
        """Sanity check: stock Odoo's frequency heuristic is live here."""
        self._make_history(self.frequent_account)
        invoice = self._orm_invoice()
        self.assertEqual(invoice.invoice_line_ids.account_id, self.frequent_account)

    def test_partner_default_beats_most_frequent_account(self):
        self._make_history(self.frequent_account)
        self._set_partner_default(self.partner_account)
        invoice = self._orm_invoice()
        self.assertEqual(invoice.invoice_line_ids.account_id, self.partner_account)
        invoice = self._create_invoice()
        self.assertEqual(invoice.invoice_line_ids.account_id, self.partner_account)

    # Learning the default from the invoice lines

    def test_autosave(self):
        self._set_partner_default(self.partner_account)
        self.assertTrue(self.partner[self.auto_update_field])
        invoice = self._create_invoice()
        with Form(invoice) as form:
            with form.invoice_line_ids.edit(0) as line:
                line.account_id = self.other_account
        self.assertEqual(self._get_partner_default(), self.other_account)

    def test_autosave_on_new_invoice(self):
        """The account picked on a line of a new invoice is learned on save."""
        self._set_partner_default(self.partner_account)
        form = self._invoice_form()
        with form.invoice_line_ids.new() as line:
            line.name = "Line without product"
            line.price_unit = 100.0
            line.account_id = self.other_account
        invoice = form.save()
        self.assertEqual(invoice.invoice_line_ids.account_id, self.other_account)
        self.assertEqual(self._get_partner_default(), self.other_account)

    def test_no_autosave(self):
        self.partner[self.auto_update_field] = False
        self._set_partner_default(self.partner_account)
        invoice = self._create_invoice()
        with Form(invoice) as form:
            with form.invoice_line_ids.edit(0) as line:
                line.account_id = self.other_account
        self.assertEqual(self._get_partner_default(), self.partner_account)

    def test_autosave_ignores_journal_default_account(self):
        self._set_partner_default(self.partner_account)
        invoice = self._create_invoice()
        invoice.invoice_line_ids.account_id = self.journal.default_account_id
        self.assertEqual(self._get_partner_default(), self.partner_account)

    def test_autosave_ignores_product_lines(self):
        self._set_partner_default(self.partner_account)
        invoice = self._create_invoice(product=self.product)
        invoice.invoice_line_ids.account_id = self.other_account
        self.assertEqual(self._get_partner_default(), self.partner_account)

    def test_autosave_without_partner_write_access(self):
        """An accountant who may not edit contacts can still edit and post."""
        user = new_test_user(
            self.env,
            login=f"accountant_{self._move_type}",
            groups="base.group_user,account.group_account_user",
        )
        self.assertFalse(self.partner.with_user(user).has_access("write"))
        self._set_partner_default(self.partner_account)
        invoice = self._create_invoice(user=user)
        self.assertEqual(invoice.invoice_line_ids.account_id, self.partner_account)
        with Form(invoice.with_user(user)) as form:
            with form.invoice_line_ids.edit(0) as line:
                line.account_id = self.other_account
        invoice.with_user(user).action_post()
        self.assertEqual(invoice.state, "posted")
        # Learning is skipped, not escalated with sudo().
        self.assertEqual(self._get_partner_default(), self.partner_account)

    # Multi-company (OCA/account-invoicing#2223)

    def test_default_is_per_company(self):
        company_b = self.company_data_2["company"]
        self._set_partner_default(self.partner_account)
        self.assertFalse(self._get_partner_default(company=company_b))
        account_b = self._create_account("PDB", "Partner default B", company=company_b)
        self._set_partner_default(account_b, company=company_b)
        self.assertEqual(self._get_partner_default(), self.partner_account)
        self.assertEqual(self._get_partner_default(company=company_b), account_b)

    def test_invoice_of_other_company_reads_its_own_default(self):
        """The invoice's company decides, not the user's current company."""
        company_a = self.env.company
        company_b = self.company_data_2["company"]
        account_b = self._create_account("PDB", "Partner default B", company=company_b)
        self._set_partner_default(self.partner_account)
        self._set_partner_default(account_b, company=company_b)
        journal_b = self.company_data_2[
            "default_journal_sale" if self.is_sale else "default_journal_purchase"
        ]
        moves = self.env["account.move"].with_context(
            allowed_company_ids=[company_a.id, company_b.id]
        )
        self.assertEqual(moves.env.company, company_a)
        invoice_b = moves.create(
            {
                "move_type": self._move_type,
                "journal_id": journal_b.id,
                "partner_id": self.partner.id,
                "invoice_date": "2026-01-01",
                "invoice_line_ids": [
                    Command.create({"name": "Line in B", "price_unit": 100.0})
                ],
            }
        )
        self.assertEqual(invoice_b.company_id, company_b)
        self.assertEqual(invoice_b.invoice_line_ids.account_id, account_b)
        # Learning from that invoice writes company B's value, not A's.
        other_b = self._create_account("OTB", "Other B", company=company_b)
        invoice_b.invoice_line_ids.account_id = other_b
        self.assertEqual(self._get_partner_default(company=company_b), other_b)
        self.assertEqual(self._get_partner_default(), self.partner_account)
