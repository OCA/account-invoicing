# Copyright 2020 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class TransmitMethodSubstitutionRule(models.Model):
    _name = "transmit.method.substitution.rule"
    _description = "Transmit Method Substitution Rule"

    name = fields.Char(required=True)
    domain = fields.Char(required=True, default="[]")
    transmit_method_id = fields.Many2one(comodel_name="transmit.method", required=True)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
    )

    @api.model
    def get_substitution_rules_by_company(self):
        substitution_rules_by_company = {}
        for (company,) in self._read_group([], ["company_id"]):
            if company:
                domain = [
                    "|",
                    ("company_id", "=", company.id),
                    ("company_id", "=", False),
                ]
                substitution_rules_by_company[company.id] = self.search(domain)
        return substitution_rules_by_company
