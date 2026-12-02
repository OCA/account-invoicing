# Copyright 2017 Forgeflow S.L.
# Copyright 2017 Serpent Consulting Services Pvt. Ltd.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
import logging


def post_init_hook(env):
    """Reset invoice line sequences after installing the module."""
    moves = env["account.move"].search([])
    if "queue.job" in env:
        logger = logging.getLogger(__name__)
        logger.info(
            "Queue jobs available: "
            f"computing line sequences in jobs for {len(moves)} invoices"
        )
        moves.delayable()._reset_sequence().split(100).delay()
    else:
        moves._reset_sequence()
