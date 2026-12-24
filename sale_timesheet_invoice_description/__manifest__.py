# Copyright 2016 Tecnativa - Carlos Dauden
# Copyright 2017 Tecnativa - Pedro M. Baeza
# Copyright 2020 Tecnativa - Manuel Calero
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
# Port to Odoo 19.0 done with AI assistance (Mistral Vibe).

{
    "name": "Timesheet details invoice description",
    "summary": "Add timesheet details in invoice line",
    "version": "19.0.1.0.0",
    "category": "Sales Management",
    "license": "AGPL-3",
    "author": "Tecnativa, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/account-invoicing",
    "depends": ["sale_timesheet"],
    "data": ["views/sale_view.xml", "views/res_config_view.xml"],
    "installable": True,
}
