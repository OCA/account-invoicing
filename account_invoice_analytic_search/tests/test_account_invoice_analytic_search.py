# Copyright 2023 ForgeFlow S.L.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestAccountMove(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.plan = cls.env["account.analytic.plan"].create({"name": "Test Plan"})
        cls.plan_2 = cls.env["account.analytic.plan"].create({"name": "Test Plan 2"})
        cls.analytic_account = cls.env["account.analytic.account"].create(
            {"name": "Distribution Account", "plan_id": cls.plan.id}
        )
        cls.analytic_account_2 = cls.env["account.analytic.account"].create(
            {"name": "Distribution Account 2", "plan_id": cls.plan.id}
        )
        cls.analytic_account_3 = cls.env["account.analytic.account"].create(
            {"name": "Distribution Account 3", "plan_id": cls.plan_2.id}
        )

    def _create_invoice(self, distributions):
        return self.env["account.move"].create(
            {
                "partner_id": self.partner_a.id,
                "move_type": "in_invoice",
                "invoice_line_ids": [
                    Command.create(
                        {
                            "product_id": self.product_a.id,
                            "price_unit": 100.0,
                            "analytic_distribution": distribution,
                        }
                    )
                    for distribution in distributions
                ],
            }
        )

    def test_compute_and_search_analytic_accounts(self):
        invoice = self._create_invoice(
            [
                {str(self.analytic_account.id): 100},
                {f"{self.analytic_account_2.id},{self.analytic_account_3.id}": 100},
                False,
            ]
        )
        self.assertEqual(
            invoice.analytic_account_ids,
            self.analytic_account | self.analytic_account_2 | self.analytic_account_3,
        )
        for account in (
            self.analytic_account,
            self.analytic_account_2,
            self.analytic_account_3,
        ):
            self.assertIn(
                invoice,
                self.env["account.move"].search(
                    [("analytic_account_ids", "in", account.ids)]
                ),
            )

    def test_analytic_accounts_updated_with_lines(self):
        invoice = self._create_invoice([{str(self.analytic_account.id): 100}])
        self.assertEqual(invoice.analytic_account_ids, self.analytic_account)
        invoice.invoice_line_ids.analytic_distribution = {
            str(self.analytic_account_2.id): 100
        }
        self.assertEqual(invoice.analytic_account_ids, self.analytic_account_2)
        self.assertFalse(
            self.env["account.move"].search(
                [
                    ("id", "=", invoice.id),
                    ("analytic_account_ids", "in", self.analytic_account.ids),
                ]
            )
        )
        invoice.invoice_line_ids.analytic_distribution = False
        self.assertFalse(invoice.analytic_account_ids)
