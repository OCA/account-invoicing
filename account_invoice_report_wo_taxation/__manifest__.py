# © 2026 Solvos Consultoría Informática (<http://www.solvos.es>)
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
{
    "name": "Account Invoice Report Without Taxation",
    "summary": """
        By default, the taxes are always shown on the account invoice report.
        Now, it can be configurable by company on the settings.
    """,
    "author": "Solvos, Odoo Community Association (OCA)",
    "license": "LGPL-3",
    "version": "19.0.1.0.0",
    "category": "Accounting & Finance",
    "website": "https://github.com/OCA/account-invoicing",
    "depends": ["account"],
    "data": [
        "views/res_config_settings_views.xml",
        "reports/account_invoice_template.xml",
    ],
    "installable": True,
}
