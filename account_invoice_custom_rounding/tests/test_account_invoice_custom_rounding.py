# Copyright 2024 Manuel Regidor <manuel.regidor@sygel.es>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command

from .common import TestAccountInvoiceCustomRoundingCommon


class TestAccountInvoiceCustomRounding(TestAccountInvoiceCustomRoundingCommon):
    def create_invoice(self):
        invoice = self.env["account.move"].create(
            {
                "company_id": self.company.id,
                "partner_id": self.partner.id,
                "move_type": "out_invoice",
                "invoice_line_ids": [
                    (
                        0,
                        False,
                        {
                            "product_id": self.product.id,
                            "quantity": 1.0,
                            "price_unit": 7757.68,
                            "tax_ids": [(6, 0, [self.tax.id])],
                        },
                    ),
                    (
                        0,
                        False,
                        {
                            "product_id": self.product.id,
                            "quantity": 1.0,
                            "price_unit": 4710.88,
                            "tax_ids": [(6, 0, [self.tax.id])],
                        },
                    ),
                ],
            }
        )
        return invoice

    def test_base_case_company_globally(self):
        self.company.write({"tax_calculation_rounding_method": "round_globally"})
        invoice = self.create_invoice()
        self.assertEqual(invoice.tax_calculation_rounding_method, "round_globally")
        self.assertAlmostEqual(invoice.amount_total, 15086.96, places=2)
        invoice.action_post()
        reverse_move = invoice._reverse_moves()
        self.assertEqual(reverse_move.tax_calculation_rounding_method, "round_globally")
        self.assertAlmostEqual(reverse_move.amount_total, 15086.96, places=2)

    def test_base_case_company_per_line(self):
        self.company.write({"tax_calculation_rounding_method": "round_per_line"})
        invoice = self.create_invoice()
        self.assertEqual(invoice.tax_calculation_rounding_method, "round_per_line")
        self.assertAlmostEqual(invoice.amount_total, 15086.95, places=2)
        invoice.action_post()
        reverse_move = invoice._reverse_moves()
        self.assertEqual(reverse_move.tax_calculation_rounding_method, "round_per_line")
        self.assertAlmostEqual(reverse_move.amount_total, 15086.95, places=2)

    def test_custom_rounding_company_globally(self):
        self.company.write({"tax_calculation_rounding_method": "round_globally"})
        self.partner.write({"tax_calculation_rounding_method": "round_per_line"})
        invoice = self.create_invoice()
        self.assertEqual(invoice.tax_calculation_rounding_method, "round_per_line")
        invoice._check_balanced({"records:": invoice})
        self.assertAlmostEqual(invoice.amount_total, 15086.95, places=2)
        invoice.write({"tax_calculation_rounding_method": "round_globally"})
        invoice._check_balanced({"records:": invoice})
        self.assertAlmostEqual(invoice.amount_total, 15086.96, places=2)
        invoice.write({"tax_calculation_rounding_method": "round_per_line"})
        invoice._check_balanced({"records:": invoice})
        self.assertAlmostEqual(invoice.amount_total, 15086.95, places=2)
        invoice.write({"tax_calculation_rounding_method": "round_globally"})
        invoice._check_balanced({"records:": invoice})
        self.assertAlmostEqual(invoice.amount_total, 15086.96, places=2)
        invoice.action_post()
        reverse_move = invoice._reverse_moves()
        self.assertEqual(reverse_move.tax_calculation_rounding_method, "round_globally")
        self.assertAlmostEqual(reverse_move.amount_total, 15086.96, places=2)

    def test_custom_rounding_company_per_line(self):
        self.company.write({"tax_calculation_rounding_method": "round_per_line"})
        self.partner.write({"tax_calculation_rounding_method": "round_globally"})
        invoice = self.create_invoice()
        self.assertEqual(invoice.tax_calculation_rounding_method, "round_globally")
        invoice._check_balanced({"records:": invoice})
        self.assertAlmostEqual(invoice.amount_total, 15086.96, places=2)
        invoice.write({"tax_calculation_rounding_method": "round_per_line"})
        invoice._check_balanced({"records:": invoice})
        self.assertAlmostEqual(invoice.amount_total, 15086.95, places=2)
        invoice.write({"tax_calculation_rounding_method": "round_globally"})
        invoice._check_balanced({"records:": invoice})
        self.assertAlmostEqual(invoice.amount_total, 15086.96, places=2)
        invoice.write({"tax_calculation_rounding_method": "round_per_line"})
        invoice._check_balanced({"records:": invoice})
        self.assertAlmostEqual(invoice.amount_total, 15086.95, places=2)
        invoice.action_post()
        reverse_move = invoice._reverse_moves()
        self.assertEqual(reverse_move.tax_calculation_rounding_method, "round_per_line")
        self.assertAlmostEqual(reverse_move.amount_total, 15086.95, places=2)

    def test_update_fiscal_position_values(self):
        """Changing a base line updates the tax lines instead of replacing them,
        so "Update Taxes and Accounts" works after a fiscal position change."""
        self.tax.invoice_repartition_line_ids.filtered(
            lambda rep: rep.repartition_type == "tax"
        ).account_id = self.env["account.account"].create(
            {"name": "Tax", "code": "TAXCR", "account_type": "liability_current"}
        )
        self.product.taxes_id = self.tax
        invoice = self.create_invoice()
        tax_line = invoice.line_ids.filtered(lambda line: line.display_type == "tax")
        invoice.invoice_line_ids[0].price_unit = 1000.0
        self.assertTrue(tax_line.exists())
        tax_10 = self.tax.copy({"name": "Tax 10", "amount": 10})
        account = invoice.invoice_line_ids[0].account_id
        account_fp = account.copy()
        invoice.fiscal_position_id = self.env["account.fiscal.position"].create(
            {
                "name": "Fiscal position",
                "tax_ids": [
                    Command.create(
                        {"tax_src_id": self.tax.id, "tax_dest_id": tax_10.id}
                    )
                ],
                "account_ids": [
                    Command.create(
                        {"account_src_id": account.id, "account_dest_id": account_fp.id}
                    )
                ],
            }
        )
        invoice.action_update_fpos_values()
        self.assertEqual(invoice.invoice_line_ids.account_id, account_fp)
        self.assertEqual(invoice.invoice_line_ids.tax_ids, tax_10)
        self.assertEqual(
            invoice.line_ids.filtered(
                lambda line: line.display_type == "tax"
            ).tax_line_id,
            tax_10,
        )
        self.assertAlmostEqual(invoice.amount_tax, 571.09, places=2)
