# Copyright 2021 Ecosoft (<http://ecosoft.co.th>)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import fields, models


class BaseSubstateType(models.Model):
    _inherit = "base.substate.type"

    model = fields.Selection(
        selection_add=[("account.move", "Account Move")],
        ondelete={"account.move": "cascade"},
    )


class AccountMove(models.Model):
    _inherit = ["account.move", "base.substate.mixin"]
    _name = "account.move"
    _state_field = "state"

    def _update_before_write_create(self, values):
        # account.move._post() can write an empty recordset. The mixin would
        # then post the substate mail template on no records, which Odoo 20
        # rejects in comment mode.
        if not self:
            state_field = self._get_state_field()
            if values.get(state_field) and not values.get("substate_id"):
                values["substate_id"] = self._get_default_substate_id(
                    values.get(state_field)
                )
            return values
        return super()._update_before_write_create(values)
