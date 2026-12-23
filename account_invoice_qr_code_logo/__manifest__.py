# Copyright 2026 NICO SOLUTIONS - ENGINEERING & IT
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
{
    "name": "Account Invoice QR Code Logo",
    "summary": "Configure the logo displayed in invoice QR codes per company",
    "version": "19.0.1.0.0",
    "category": "Accounting",
    "author": "NICO-SOLUTIONS, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/account-invoicing",
    "license": "AGPL-3",
    "depends": ["account"],
    "data": [
        "views/res_config_settings_views.xml",
        "views/report_template.xml",
        "views/report_invoice.xml",
        "views/base_document_layout_views.xml",
    ],
}
