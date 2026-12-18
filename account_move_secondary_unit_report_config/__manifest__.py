# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Account Move Secondary Unit Report Config",
    "summary": "Apply the secondary unit report settings to invoices and bills",
    "version": "18.0.1.0.0",
    "category": "Accounting",
    "license": "AGPL-3",
    "website": "https://github.com/OCA/account-invoicing",
    "author": "Quartile, Odoo Community Association (OCA)",
    "depends": [
        "account_move_secondary_unit",
        "product_secondary_unit_report_config",
    ],
    "data": [
        "security/account_move_secondary_unit_report_config_groups.xml",
        "report/report_invoice.xml",
    ],
    "maintainers": ["yostashiro", "aungkokolin1997"],
    "installable": True,
    "auto_install": True,
}
