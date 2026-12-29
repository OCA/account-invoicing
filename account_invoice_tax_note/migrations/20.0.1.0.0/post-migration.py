# Copyright 2026 ForgeFlow S.L.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html)

from openupgradelib import openupgrade


def migrate(cr, version):
    if not version:
        return
    openupgrade.convert_field_to_html(
        cr, "account_tax_group", "report_note", "report_note", translate=True
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE account_tax tax
        SET invoice_legal_notes = tax_group.report_note
        FROM account_tax_group tax_group
        WHERE tax_group.id = tax.tax_group_id
            AND tax_group.report_note IS NOT NULL
            AND tax.invoice_legal_notes IS NULL
        """,
    )
