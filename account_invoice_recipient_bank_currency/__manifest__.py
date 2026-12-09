# Copyright 2024 ForgeFlow (http://www.forgeflow.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
{
    "name": "Account Invoice Recipient Bank Currency",
    "summary": "Fill the recipient bank of invoices using the invoice currency",
    "author": "ForgeFlow S.L., Odoo Community Association (OCA)",
    "license": "AGPL-3",
    "website": "https://github.com/OCA/account-invoicing",
    "category": "Accounting",
    "version": "20.0.1.0.0",
    "depends": ["account"],
    "data": ["views/res_partner_bank_views.xml"],
    "installable": True,
    "application": False,
}
