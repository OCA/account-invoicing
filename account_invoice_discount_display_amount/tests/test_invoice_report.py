# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from .common import TestInvoiceDiscountDisplayCommon


class TestInvoiceReport(TestInvoiceDiscountDisplayCommon):
    def _render(self, invoice):
        html, _report_type = self.env["ir.actions.report"]._render_qweb_html(
            "account.account_invoices", invoice.ids
        )
        return html.decode()

    def test_default_setting(self):
        company = self.env["res.company"].create({"name": "Test Company"})
        self.assertTrue(company.invoice_display_discount_with_tax)

    def test_report_discount_with_tax(self):
        self.env.company.invoice_display_discount_with_tax = True
        html = self._render(self.invoice)
        self.assertIn("td_discount_total", html)
        self.assertNotIn("td_subtotal_without_discount", html)
        self.assertNotIn("td_discount_subtotal", html)

    def test_report_discount_without_tax(self):
        self.env.company.invoice_display_discount_with_tax = False
        html = self._render(self.invoice)
        self.assertIn("td_subtotal_without_discount", html)
        self.assertIn("td_discount_subtotal", html)
        self.assertNotIn("td_discount_total", html)

    def test_report_without_discount(self):
        self.invoice.invoice_line_ids.discount = 0
        for with_tax in (True, False):
            self.env.company.invoice_display_discount_with_tax = with_tax
            html = self._render(self.invoice)
            self.assertNotIn("td_discount_total", html)
            self.assertNotIn("td_subtotal_without_discount", html)
            self.assertNotIn("td_discount_subtotal", html)
