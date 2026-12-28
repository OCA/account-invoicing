# Copyright 2020 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, models
from odoo.tools.safe_eval import safe_eval


class AccountMove(models.Model):
    _inherit = "account.move"

    @api.model_create_multi
    def create(self, vals_list):
        invoices = super().create(vals_list)
        invoices.apply_transmit_method_substitutions()
        return invoices

    def get_substitution_transmit_method(self, substitution_rules):
        transmit_method_id = False
        for substitution_rule in substitution_rules:
            domain = safe_eval(substitution_rule.domain) + [("id", "in", self.ids)]
            if self.search(domain):
                if (
                    transmit_method_id
                    and transmit_method_id != substitution_rule.transmit_method_id
                ):
                    # conflict between rules, we set the transmit
                    return False
                transmit_method_id = substitution_rule.transmit_method_id
        return transmit_method_id

    def apply_transmit_method_substitutions(self):
        substitution_rule_model = self.env["transmit.method.substitution.rule"]
        substitution_rules_by_company = (
            substitution_rule_model.get_substitution_rules_by_company()
        )
        for company, invoices in self._read_group(
            [("id", "in", self.ids), ("transmit_method_id", "!=", False)],
            ["company_id"],
            ["id:recordset"],
        ):
            company_rules = substitution_rules_by_company.get(company.id)
            if company_rules is None:
                company_rules = substitution_rule_model.search(
                    [("company_id", "=", False)]
                )
            for invoice in invoices.with_company(company):
                transmit_method_id = invoice.get_substitution_transmit_method(
                    company_rules
                )
                if transmit_method_id:
                    invoice.write({"transmit_method_id": transmit_method_id.id})
