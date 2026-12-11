# Copyright 2020 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.tests import tagged
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


@tagged("post_install", "-at_install")
class TestAccountInvoiceTransmitMethodSubstitutionRule(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "name",
                "street": "street",
                "zip": "01545",
                "city": "city",
                "country_id": cls.env.ref("base.us").id,
                "email": "email@email",
            }
        )
        rule_model = cls.env["transmit.method.substitution.rule"]
        rule_model.search([]).write({"active": False})
        cls.post_rule, cls.mail_rule = rule_model.create(
            [
                {
                    "name": "Post when partner has no email",
                    "domain": "[('partner_id.email', '=', False)]",
                    "transmit_method_id": cls.env.ref(
                        "account_invoice_transmit_method.post"
                    ).id,
                },
                {
                    "name": "Email when partner has no address",
                    "domain": repr(
                        [
                            "|",
                            "|",
                            "|",
                            ("partner_id.city", "=", False),
                            ("partner_id.street", "=", False),
                            ("partner_id.zip", "=", False),
                            ("partner_id.country_id", "=", False),
                        ]
                    ),
                    "transmit_method_id": cls.env.ref(
                        "account_invoice_transmit_method.mail"
                    ).id,
                },
            ]
        )

    def test_create_invoice_for_partner_without_email(self):
        self.partner.email = False
        invoice = self.env["account.move"].create(
            {
                "partner_id": self.partner.id,
                "transmit_method_id": self.env.ref(
                    "account_invoice_transmit_method.mail"
                ).id,
            }
        )
        self.assertEqual(
            invoice.transmit_method_id,
            self.env.ref("account_invoice_transmit_method.post"),
        )

    def test_create_invoice_for_partner_without_address(self):
        self.partner.street = False
        invoice = self.env["account.move"].create(
            {
                "partner_id": self.partner.id,
                "transmit_method_id": self.env.ref(
                    "account_invoice_transmit_method.post"
                ).id,
            }
        )
        self.assertEqual(
            invoice.transmit_method_id,
            self.env.ref("account_invoice_transmit_method.mail"),
        )

    def test_create_invoice_for_partner_without_address_email(self):
        """In case of conflict between rules, we keep the transmit method"""
        self.partner.street = False
        self.partner.email = False
        invoice = self.env["account.move"].create(
            {
                "partner_id": self.partner.id,
                "transmit_method_id": self.env.ref(
                    "account_invoice_transmit_method.post"
                ).id,
            }
        )
        self.assertEqual(
            invoice.transmit_method_id,
            self.env.ref("account_invoice_transmit_method.post"),
        )

    def test_create_invoice_for_partner_with_address_and_email(self):
        """If any rule is applicable, the transmit method is unchanged"""
        invoice = self.env["account.move"].create(
            {
                "partner_id": self.partner.id,
                "transmit_method_id": self.env.ref(
                    "account_invoice_transmit_method.post"
                ).id,
            }
        )
        self.assertEqual(
            invoice.transmit_method_id,
            self.env.ref("account_invoice_transmit_method.post"),
        )
        invoice = self.env["account.move"].create(
            {
                "partner_id": self.partner.id,
                "transmit_method_id": self.env.ref(
                    "account_invoice_transmit_method.mail"
                ).id,
            }
        )
        self.assertEqual(
            invoice.transmit_method_id,
            self.env.ref("account_invoice_transmit_method.mail"),
        )

    def test_create_invoice_without_transmit_method(self):
        """If the transmit method is unset, we don't apply any rule"""
        self.partner.street = False
        invoice = self.env["account.move"].create({"partner_id": self.partner.id})
        self.assertFalse(invoice.transmit_method_id)

    def test_create_invoice_without_any_rule(self):
        self.env["transmit.method.substitution.rule"].search([]).unlink()
        self.partner.email = False
        invoice = self.env["account.move"].create(
            {
                "partner_id": self.partner.id,
                "transmit_method_id": self.env.ref(
                    "account_invoice_transmit_method.mail"
                ).id,
            }
        )
        self.assertEqual(
            invoice.transmit_method_id,
            self.env.ref("account_invoice_transmit_method.mail"),
        )

    def test_create_invoice_with_archived_rule(self):
        self.post_rule.active = False
        self.partner.email = False
        invoice = self.env["account.move"].create(
            {
                "partner_id": self.partner.id,
                "transmit_method_id": self.env.ref(
                    "account_invoice_transmit_method.mail"
                ).id,
            }
        )
        self.assertEqual(
            invoice.transmit_method_id,
            self.env.ref("account_invoice_transmit_method.mail"),
        )

    def test_batch_create_keeps_nonmatching_invoice_method(self):
        """Only the invoice matching a rule should change its method."""
        matching_partner = self.partner.copy(
            {"name": "Customer without email", "email": False}
        )
        mail = self.env.ref("account_invoice_transmit_method.mail")
        post = self.env.ref("account_invoice_transmit_method.post")

        matching_invoice, nonmatching_invoice = self.env["account.move"].create(
            [
                {
                    "partner_id": matching_partner.id,
                    "company_id": self.env.company.id,
                    "transmit_method_id": mail.id,
                },
                {
                    "partner_id": self.partner.id,
                    "company_id": self.env.company.id,
                    "transmit_method_id": mail.id,
                },
            ]
        )

        self.assertEqual(matching_invoice.transmit_method_id, post)
        self.assertEqual(
            nonmatching_invoice.transmit_method_id,
            mail,
            "An invoice that matches no rule must keep its transmission method.",
        )

    def test_batch_create_uses_separate_rules(self):
        no_email = self.partner.copy({"email": False})
        no_address = self.partner.copy({"street": False})
        mail = self.env.ref("account_invoice_transmit_method.mail")
        post = self.env.ref("account_invoice_transmit_method.post")

        first, second = self.env["account.move"].create(
            [
                {
                    "partner_id": no_email.id,
                    "transmit_method_id": mail.id,
                },
                {
                    "partner_id": no_address.id,
                    "transmit_method_id": post.id,
                },
            ]
        )

        self.assertEqual(first.transmit_method_id, post)
        self.assertEqual(second.transmit_method_id, mail)

    def test_batch_conflict_does_not_block_other_invoice(self):
        conflicting_partner = self.partner.copy({"email": False, "street": False})
        matching_partner = self.partner.copy({"email": False})
        mail = self.env.ref("account_invoice_transmit_method.mail")
        post = self.env.ref("account_invoice_transmit_method.post")

        conflicting, matching = self.env["account.move"].create(
            [
                {
                    "partner_id": conflicting_partner.id,
                    "transmit_method_id": mail.id,
                },
                {
                    "partner_id": matching_partner.id,
                    "transmit_method_id": mail.id,
                },
            ]
        )

        self.assertEqual(conflicting.transmit_method_id, mail)
        self.assertEqual(matching.transmit_method_id, post)

    def test_duplicate_matching_rules_with_same_method(self):
        self.post_rule.copy({"name": "Second matching Post rule"})
        matching_partner = self.partner.copy({"email": False})
        mail = self.env.ref("account_invoice_transmit_method.mail")
        post = self.env.ref("account_invoice_transmit_method.post")

        invoice = self.env["account.move"].create(
            {
                "partner_id": matching_partner.id,
                "transmit_method_id": mail.id,
            }
        )

        self.assertEqual(invoice.transmit_method_id, post)

    def test_batch_create_as_accounting_user(self):
        company = self.env.company
        user = new_test_user(
            self.env,
            login="transmit_rule_test_user",
            groups="base.group_user,account.group_account_invoice",
            company_id=company.id,
        )
        self.assertFalse(user.has_group("account.group_account_manager"))

        journal = self.env["account.journal"].create(
            {
                "name": "Transmission test sales",
                "code": "TRUSR",
                "type": "sale",
                "company_id": company.id,
            }
        )
        matching_partner = self.partner.copy({"email": False})
        mail = self.env.ref("account_invoice_transmit_method.mail")
        post = self.env.ref("account_invoice_transmit_method.post")

        moves = self.env["account.move"].with_user(user).with_company(company)
        matching, nonmatching = moves.create(
            [
                {
                    "move_type": "out_invoice",
                    "journal_id": journal.id,
                    "partner_id": matching_partner.id,
                    "transmit_method_id": mail.id,
                },
                {
                    "move_type": "out_invoice",
                    "journal_id": journal.id,
                    "partner_id": self.partner.id,
                    "transmit_method_id": mail.id,
                },
            ]
        )

        self.assertFalse(matching.env.su)
        self.assertEqual(matching.create_uid, user)
        self.assertEqual(nonmatching.create_uid, user)
        self.assertEqual(matching.transmit_method_id, post)
        self.assertEqual(nonmatching.transmit_method_id, mail)

    def test_batch_create_keeps_company_rules_separate(self):
        company_a = self.env.company
        company_b = self.env["res.company"].create(
            {
                "name": "Transmission company B",
                "currency_id": company_a.currency_id.id,
            }
        )
        self.env["account.chart.template"].try_loading(
            "generic_coa", company=company_b, install_demo=False
        )
        company_b.currency_id = company_a.currency_id
        if not company_b.account_fiscal_country_id:
            company_b.account_fiscal_country_id = self.env.ref("base.us")

        journal_a, journal_b = self.env["account.journal"].create(
            [
                {
                    "name": "Transmission sales A",
                    "code": "TRA3",
                    "type": "sale",
                    "company_id": company_a.id,
                },
                {
                    "name": "Transmission sales B",
                    "code": "TRB3",
                    "type": "sale",
                    "company_id": company_b.id,
                },
            ]
        )

        self.post_rule.company_id = company_a
        self.mail_rule.write(
            {
                "company_id": company_b.id,
                "domain": self.post_rule.domain,
            }
        )

        user = new_test_user(
            self.env,
            login="transmit_multicompany_user",
            groups="base.group_user,account.group_account_invoice",
            company_id=company_a.id,
            company_ids=[(6, 0, [company_a.id, company_b.id])],
        )
        self.assertFalse(user.has_group("account.group_account_manager"))

        partner = self.partner.copy({"email": False})
        mail = self.env.ref("account_invoice_transmit_method.mail")
        post = self.env.ref("account_invoice_transmit_method.post")
        moves = (
            self.env["account.move"]
            .with_user(user)
            .with_context(allowed_company_ids=[company_a.id, company_b.id])
        )
        invoice_a, invoice_b = moves.create(
            [
                {
                    "move_type": "out_invoice",
                    "company_id": company_a.id,
                    "journal_id": journal_a.id,
                    "partner_id": partner.id,
                    "transmit_method_id": mail.id,
                },
                {
                    "move_type": "out_invoice",
                    "company_id": company_b.id,
                    "journal_id": journal_b.id,
                    "partner_id": partner.id,
                    "transmit_method_id": post.id,
                },
            ]
        )

        self.assertFalse(invoice_a.env.su)
        self.assertEqual(invoice_a.company_id, company_a)
        self.assertEqual(invoice_b.company_id, company_b)
        self.assertEqual(invoice_a.transmit_method_id, post)
        self.assertEqual(invoice_b.transmit_method_id, mail)

    def test_global_rule_with_and_without_company_rules(self):
        self.post_rule.company_id = False
        partner = self.partner.copy({"email": False})
        mail = self.env.ref("account_invoice_transmit_method.mail")
        post = self.env.ref("account_invoice_transmit_method.post")
        journal = self.env["account.journal"].create(
            {
                "name": "Shared rule sales",
                "code": "TRGLB",
                "type": "sale",
                "company_id": self.env.company.id,
            }
        )

        for local_rule_active in (True, False):
            with self.subTest(company_rule_active=local_rule_active):
                self.mail_rule.active = local_rule_active
                invoice = self.env["account.move"].create(
                    {
                        "move_type": "out_invoice",
                        "journal_id": journal.id,
                        "partner_id": partner.id,
                        "transmit_method_id": mail.id,
                    }
                )
                self.assertEqual(
                    invoice.transmit_method_id,
                    post,
                    "The shared Post rule must apply in both cases.",
                )

    def test_rule_company_defaults_to_active_company(self):
        company_a = self.env.company
        company_b = self.env["res.company"].create({"name": "Active rule company B"})
        user = new_test_user(
            self.env,
            login="transmit_active_company_manager",
            groups="base.group_user,account.group_account_manager",
            company_id=company_a.id,
            company_ids=[(6, 0, [company_a.id, company_b.id])],
        )
        self.assertNotIn("default_company_id", self.env.context)
        rules = (
            self.env["transmit.method.substitution.rule"]
            .with_user(user)
            .with_context(allowed_company_ids=[company_b.id, company_a.id])
        )
        self.assertFalse(rules.env.su)
        self.assertEqual(rules.env.user.company_id, company_a)
        self.assertEqual(rules.env.company, company_b)

        rule = rules.create(
            {
                "name": "Rule created while company B is active",
                "domain": "[]",
                "transmit_method_id": self.env.ref(
                    "account_invoice_transmit_method.post"
                ).id,
            }
        )
        self.assertEqual(
            rule.company_id,
            company_b,
            "A new rule must use the active company, not the user's main company.",
        )

    def test_rule_domain_uses_invoice_company(self):
        company_a = self.env.company
        company_b = self.env["res.company"].create(
            {
                "name": "Property rule company B",
                "currency_id": company_a.currency_id.id,
            }
        )
        self.env["account.chart.template"].try_loading(
            "generic_coa", company=company_b, install_demo=False
        )
        company_b.currency_id = company_a.currency_id
        if not company_b.account_fiscal_country_id:
            company_b.account_fiscal_country_id = self.env.ref("base.us")
        journal = self.env["account.journal"].create(
            {
                "name": "Property rule sales B",
                "code": "TRPB",
                "type": "sale",
                "company_id": company_b.id,
            }
        )
        mail = self.env.ref("account_invoice_transmit_method.mail")
        post = self.env.ref("account_invoice_transmit_method.post")
        partner = self.partner.copy({"name": "Shared customer with company settings"})
        partner.with_company(company_a).customer_invoice_transmit_method_id = mail
        partner.with_company(company_b).customer_invoice_transmit_method_id = post
        self.assertEqual(
            partner.with_company(company_a).customer_invoice_transmit_method_id,
            mail,
        )
        self.assertEqual(
            partner.with_company(company_b).customer_invoice_transmit_method_id,
            post,
        )
        self.mail_rule.active = False
        self.post_rule.write(
            {
                "company_id": company_b.id,
                "domain": repr(
                    [
                        (
                            "partner_id.customer_invoice_transmit_method_id",
                            "=",
                            post.id,
                        )
                    ]
                ),
            }
        )
        user = new_test_user(
            self.env,
            login="transmit_property_company_user",
            groups="base.group_user,account.group_account_invoice",
            company_id=company_a.id,
            company_ids=[(6, 0, [company_a.id, company_b.id])],
        )
        moves = (
            self.env["account.move"]
            .with_user(user)
            .with_context(allowed_company_ids=[company_a.id, company_b.id])
        )
        self.assertFalse(moves.env.su)
        self.assertEqual(moves.env.company, company_a)

        invoice = moves.create(
            {
                "move_type": "out_invoice",
                "company_id": company_b.id,
                "journal_id": journal.id,
                "partner_id": partner.id,
                "transmit_method_id": mail.id,
            }
        )
        self.assertEqual(invoice.company_id, company_b)
        self.assertEqual(
            invoice.transmit_method_id,
            post,
            "Company B's invoice rule must read the customer's company B setting.",
        )
