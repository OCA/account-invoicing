# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestAccountMoveSecondaryUnitReportConfig(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.groups_id |= cls.env.ref("uom.group_uom")
        uom_unit = cls.env.ref("uom.product_uom_unit")
        template = cls.env["product.template"].create(
            {
                "name": "Test Product",
                "uom_id": uom_unit.id,
                "uom_po_id": uom_unit.id,
                "secondary_uom_ids": [
                    Command.create(
                        {"name": "Box 12", "uom_id": uom_unit.id, "factor": 12}
                    )
                ],
            }
        )
        cls.line_vals = {
            "product_id": template.product_variant_id.id,
            "product_uom_id": uom_unit.id,
            "secondary_uom_id": template.secondary_uom_ids.id,
            "secondary_uom_qty": 3,
            "quantity": 36,
            "price_unit": 7,
            "tax_ids": False,
        }
        cls.company = cls.env.company
        cls.company.write(
            {
                "secondary_uom_price_display_sale": "secondary",
                "secondary_uom_price_display_purchase": "primary",
            }
        )

    def _render(self, move_type):
        move = self.env["account.move"].create(
            {
                "move_type": move_type,
                "partner_id": self.partner_a.id,
                "invoice_date": "2026-01-01",
                "invoice_line_ids": [Command.create(dict(self.line_vals))],
            }
        )
        html = self.env["ir.actions.report"]._render_qweb_html(
            "account.account_invoices", move.ids
        )[0]
        return html.decode()

    def test_report_follows_document_type(self):
        """Invoices use the Sales settings and bills the Purchase settings."""
        invoice_html = self._render("out_invoice")
        self.assertIn("84.00", invoice_html)
        self.assertNotIn("7.00", invoice_html)
        bill_html = self._render("in_invoice")
        self.assertIn("7.00", bill_html)
        self.assertNotIn("84.00", bill_html)
        self.company.secondary_uom_price_display_purchase = "both"
        bill_html = self._render("in_invoice")
        self.assertIn("7.00", bill_html)
        self.assertIn("84.00", bill_html)
