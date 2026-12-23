# Copyright 2024 ForgeFlow (http://www.forgeflow.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import fields
from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


class TestAccountInvoiceRecipientBankCurrency(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.account_move_model = cls.env["account.move"]
        cls.journal_model = cls.env["account.journal"]
        cls.partner_model = cls.env["res.partner"]
        cls.partner_bank_model = cls.env["res.partner.bank"]
        cls.company = cls.env.company
        (cls.env.ref("base.EUR") | cls.env.ref("base.DKK")).active = True

        cls.journal = cls.journal_model.create(
            {
                "name": "Test Journal",
                "code": "tSAL",
                "type": "sale",
                "company_id": cls.company.id,
            }
        )
        cls.partner = cls.partner_model.create(
            {
                "name": "Test Partner",
                "company_id": cls.company.id,
            }
        )

        cls.bank_acc1 = cls.partner_bank_model.create(
            {
                "account_number": "1234567890",
                "partner_id": cls.partner.id,
                "currency_id": cls.env.ref("base.USD").id,
                "sequence": 1,
                "allow_out_payment": True,
            }
        )
        cls.bank_acc2 = cls.partner_bank_model.create(
            {
                "account_number": "0987654321",
                "partner_id": cls.partner.id,
                "currency_id": cls.env.ref("base.EUR").id,
                "sequence": 2,
                "allow_out_payment": True,
            }
        )
        cls.bank_acc3 = cls.partner_bank_model.create(
            {
                "account_number": "1112223334",
                "partner_id": cls.partner.id,
                "currency_id": cls.env.ref("base.USD").id,
                "sequence": 3,
                "allow_out_payment": True,
            }
        )
        cls.bank_acc4 = cls.partner_bank_model.create(
            {
                "account_number": "9998887776",
                "partner_id": cls.partner.id,
                "currency_id": cls.env.ref("base.EUR").id,
                "sequence": 4,
                "allow_out_payment": True,
            }
        )

    def test_account_invoice_recipient_bank_currency(self):
        invoice_USD = self.account_move_model.create(
            {
                "partner_id": self.partner.id,
                "journal_id": self.journal.id,
                "date": fields.Date.today(),
                "currency_id": self.env.ref("base.USD").id,
            }
        )
        invoice_EUR = self.account_move_model.create(
            {
                "partner_id": self.partner.id,
                "journal_id": self.journal.id,
                "date": fields.Date.today(),
                "currency_id": self.env.ref("base.EUR").id,
            }
        )
        invoice_DKK = self.account_move_model.create(
            {
                "partner_id": self.partner.id,
                "journal_id": self.journal.id,
                "date": fields.Date.today(),
                "currency_id": self.env.ref("base.DKK").id,
            }
        )

        self.assertEqual(invoice_USD.partner_bank_id, self.bank_acc1)
        self.assertEqual(invoice_EUR.partner_bank_id, self.bank_acc2)
        self.assertEqual(invoice_DKK.partner_bank_id, self.bank_acc1)

        self.bank_acc4.sequence = 1
        self.bank_acc3.sequence = 2
        self.bank_acc2.sequence = 3
        self.bank_acc1.sequence = 4
        # The standard proposal follows the order of the partner bank accounts
        self.partner.invalidate_recordset(["bank_ids"])
        invoice_USD._compute_partner_bank_id()
        invoice_EUR._compute_partner_bank_id()
        invoice_DKK._compute_partner_bank_id()

        self.assertEqual(invoice_USD.partner_bank_id, self.bank_acc3)
        self.assertEqual(invoice_EUR.partner_bank_id, self.bank_acc4)
        self.assertEqual(invoice_DKK.partner_bank_id, self.bank_acc4)

        # some modules change the relation to a restrict, so empty the value
        # before unlink
        invoice_DKK.partner_bank_id = False
        invoice_USD.partner_bank_id = False
        self.bank_acc1.unlink()
        self.bank_acc3.unlink()
        invoice_USD._compute_partner_bank_id()
        invoice_EUR._compute_partner_bank_id()
        invoice_DKK._compute_partner_bank_id()

        self.assertEqual(invoice_USD.partner_bank_id, self.bank_acc4)
        self.assertEqual(invoice_EUR.partner_bank_id, self.bank_acc4)
        self.assertEqual(invoice_DKK.partner_bank_id, self.bank_acc4)


@tagged("post_install", "-at_install")
class TestPartnerBankCurrency(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.eur = cls.setup_other_currency("EUR")
        cls.gbp = cls.setup_other_currency("GBP")
        cls.company_currency = cls.env.company.currency_id
        partner = cls.env.company.partner_id
        partner.bank_ids.unlink()
        bank_model = cls.env["res.partner.bank"]
        # The standard proposes the first one: in another currency
        cls.bank_gbp = bank_model.create(
            {
                "account_number": "TEST-GBP",
                "partner_id": partner.id,
                "currency_id": cls.gbp.id,
                "allow_out_payment": True,
                "sequence": 1,
            }
        )
        cls.bank_eur = bank_model.create(
            {
                "account_number": "TEST-EUR",
                "partner_id": partner.id,
                "currency_id": cls.eur.id,
                "allow_out_payment": True,
                "sequence": 2,
            }
        )
        cls.bank_company_currency = bank_model.create(
            {
                "account_number": "TEST-COMPANY-CURRENCY",
                "partner_id": partner.id,
                "currency_id": cls.company_currency.id,
                "allow_out_payment": True,
                "sequence": 3,
            }
        )

    def _invoice(self, currency):
        return self.init_invoice(
            "out_invoice", products=self.product_a, currency=currency
        )

    def test_bank_in_invoice_currency(self):
        self.assertEqual(self._invoice(self.eur).partner_bank_id, self.bank_eur)
        self.assertEqual(self._invoice(self.gbp).partner_bank_id, self.bank_gbp)
        self.assertEqual(
            self._invoice(self.company_currency).partner_bank_id,
            self.bank_company_currency,
        )

    def test_bank_without_currency_accepted(self):
        self.bank_company_currency.currency_id = False
        self.bank_company_currency.sequence = 0
        # The account without currency is valid for any currency
        self.assertEqual(
            self._invoice(self.eur).partner_bank_id, self.bank_company_currency
        )

    def test_no_bank_in_invoice_currency(self):
        self.bank_eur.active = False
        # Nothing better: the standard account is kept
        self.assertEqual(self._invoice(self.eur).partner_bank_id, self.bank_gbp)

    def test_currency_change_recomputes_bank(self):
        move_form = Form(
            self.env["account.move"].with_context(default_move_type="out_invoice")
        )
        move_form.partner_id = self.partner_a
        move_form.currency_id = self.eur
        self.assertEqual(move_form.partner_bank_id, self.bank_eur)
        move_form.currency_id = self.company_currency
        self.assertEqual(move_form.partner_bank_id, self.bank_company_currency)
