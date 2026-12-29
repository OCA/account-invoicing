# Copyright 2026 NICO SOLUTIONS - ENGINEERING & IT (https://www.nico-solutions.de)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tools.image import image_data_uri

from odoo.addons.base.tests.common import BaseCommon

CUSTOM_LOGO = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
    "/x8AAwMCAO+/SAAAAABJRU5ErkJggg=="
)


class TestBaseDocumentLayout(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.report_layout = cls.env.ref("web.report_layout_standard")

    def setUp(self):
        super().setUp()
        self.company.external_report_layout_id = False
        self.layout = self.env["base.document.layout"].create(
            {
                "company_id": self.company.id,
                "report_layout_id": self.report_layout.id,
                "qr_code": True,
                "account_number": "DE89370400440532013000",
            }
        )

    def _compute_preview(self):
        self.layout._compute_preview()
        return str(self.layout.preview)

    def test_qr_code_logo_preview_odoo(self):
        self.layout.invoice_qr_code_logo_mode = "odoo"
        preview = self._compute_preview()
        self.assertIn(
            'src="/account/static/src/img/Odoo_logo_O.svg"',
            preview,
        )

    def test_qr_code_logo_preview_company(self):
        logo = self.company.logo
        self.assertTrue(logo)
        self.layout.invoice_qr_code_logo_mode = "company"
        preview = self._compute_preview()
        self.assertIn(
            f'src="{image_data_uri(logo)}"',
            preview,
        )

    def test_qr_code_logo_preview_custom(self):
        self.layout.invoice_qr_code_custom_logo = CUSTOM_LOGO
        self.layout.invoice_qr_code_logo_mode = "custom"
        logo = self.layout.invoice_qr_code_custom_logo
        self.assertTrue(logo)
        preview = self._compute_preview()
        self.assertIn(
            f'src="{image_data_uri(logo)}"',
            preview,
        )

    def test_qr_code_logo_preview_none(self):
        self.layout.invoice_qr_code_logo_mode = "none"
        preview = self._compute_preview()
        self.assertNotIn(
            'id="qrcode_odoo_logo"',
            preview,
        )
