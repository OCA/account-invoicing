# Copyright 2026 Moduon Team S.L.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, models


class AccountMoveSendBatchWizard(models.TransientModel):
    _inherit = "account.move.send.batch.wizard"

    @api.model
    def _get_alerts(self, moves, moves_data):
        """Block self-bills that are not posted.

        They may be sent alone, but the cron that sends batches only processes
        posted ones: an unposted self-bill would wait, and be sent unattended
        once posted.
        """
        alerts = super()._get_alerts(moves, moves_data)
        if unposted := moves.filtered(lambda move: move.state != "posted"):
            alerts["account_invoice_supplier_self_invoice_unposted"] = {
                "level": "danger",
                "message": self.env._(
                    "Only posted self-bills can be sent in batch: %s",
                    ", ".join(unposted.mapped("display_name")),
                ),
                "action_text": self.env._("View Bills"),
                "action": unposted._get_records_action(
                    name=self.env._("Unposted Self-Bills")
                ),
            }
        return alerts
