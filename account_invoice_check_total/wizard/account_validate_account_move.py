# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import models


class ValidateAccountMove(models.TransientModel):
    _inherit = "validate.account.move"

    def validate_move(self):
        self.move_ids._check_verification_total()
        return super().validate_move()
