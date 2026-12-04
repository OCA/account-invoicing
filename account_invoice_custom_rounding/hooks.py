# Copyright 2026 Luis David Rodríguez <luis.rodriguez@dixmit.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from odoo.tools.sql import column_exists, create_column

_logger = logging.getLogger(__name__)


def pre_init_hook(env):
    """Precreate account_move.tax_calculation_rounding_method and fill it with
    the company's rounding method, to avoid the ORM calling its compute method
    on every existing move, which is slow on databases with many moves.

    At install time no partner has a rounding method set yet, so the company
    value is exactly what the compute method would return."""
    if column_exists(env.cr, "account_move", "tax_calculation_rounding_method"):
        return
    _logger.info("Creating column account_move.tax_calculation_rounding_method")
    create_column(env.cr, "account_move", "tax_calculation_rounding_method", "varchar")
    env.cr.execute(
        """
        UPDATE account_move am
        SET tax_calculation_rounding_method = rc.tax_calculation_rounding_method
        FROM res_company rc
        WHERE rc.id = am.company_id
        """
    )
    _logger.info(
        "%s moves set with their company's tax calculation rounding method",
        env.cr.rowcount,
    )
