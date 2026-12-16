# Copyright 2012 Therp BV (<http://therp.nl>)
# Copyright 2013-2018 BCIM SPRL (<http://www.bcim.be>)
# Copyright 2022 Simone Rubino - TAKOBI
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from odoo import api, models

_logger = logging.getLogger(__name__)


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    @api.model
    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)
        # On a new invoice line, Odoo proposes the journal's default account as a
        # plain default value, so _compute_account_id never runs for that line.
        # Drop it when the partner has a default account, so the compute (which
        # sets it, and the taxes after it) decides.
        if defaults.get("account_id") and self._get_partner_default_from_context():
            del defaults["account_id"]
        return defaults

    @api.model
    def _get_partner_default_from_context(self):
        """Partner default account for a line being created in the invoice form."""
        context = self.env.context
        if context.get("quick_encoding_vals") or context.get(
            "default_display_type", "product"
        ) not in ("product", False):
            return self.env["account.account"]
        journal = self.env["account.journal"].browse(context.get("journal_id"))
        partner = self.env["res.partner"].browse(context.get("default_partner_id"))
        if not partner or journal.type not in ("sale", "purchase"):
            return self.env["account.account"]
        partner = partner.commercial_partner_id.with_company(journal.company_id)
        if journal.type == "sale":
            return partner.property_account_income
        return partner.property_account_expense

    def _get_partner_default_account(self):
        """Default account of the invoice partner for this line, in its company.

        Only for invoice lines without product: a product's own account wins.
        """
        self.ensure_one()
        move = self.move_id
        if (
            self.display_type != "product"
            or self.product_id
            or not move.is_invoice(include_receipts=True)
        ):
            return self.env["account.account"]
        partner = move.commercial_partner_id.with_company(move.company_id)
        if move.is_sale_document(include_receipts=True):
            return partner.property_account_income
        return partner.property_account_expense

    def _compute_account_id(self):
        # Odoo 18 already proposes, on a line without product, the account most
        # used with the partner; the partner's default account overrides it.
        res = super()._compute_account_id()
        for line in self:
            account = line._get_partner_default_account()
            if account:
                line.account_id = account
        return res

    def write(self, vals):
        res = super().write(vals)
        self._update_partner_income_expense_default_accounts()
        return res

    def _get_updateable_income_expense_lines(self):
        """
        Return lines:
            - With an account
            - With a partner
            - Without a product
            - Without the account set from the journal
        """
        return self.filtered(
            lambda line: (
                line.display_type == "product"
                and line.account_id
                and line.move_id.partner_id
                and not line.product_id
            )
            and not (
                line.journal_id
                and line.account_id == line.journal_id.default_account_id
            )
        )

    def _update_partner_income_expense_default_accounts(self):
        """
        Update the partner default account.
        As the account is unique on partner and to avoid too
        much writes, group lines per invoice and update with the first line
        account
        """
        for invoice, lines in self.grouped("move_id").items():
            line_to_update = lines._get_updateable_income_expense_lines()[:1]
            if not line_to_update or not invoice.is_invoice(include_receipts=True):
                continue
            # The value of the invoice's company, whatever the current one is.
            partner = invoice.commercial_partner_id.with_company(invoice.company_id)
            if invoice.is_purchase_document(include_receipts=True):
                field, auto_update = (
                    "property_account_expense",
                    partner.auto_update_account_expense,
                )
            else:
                field, auto_update = (
                    "property_account_income",
                    partner.auto_update_account_income,
                )
            if not auto_update or partner[field] == line_to_update.account_id:
                continue
            if not partner.has_access("write"):
                # Learning the default is a convenience: never block editing or
                # posting an invoice for it, and never escalate with sudo().
                _logger.debug(
                    "Not saving %s on partner %s: no write access", field, partner.id
                )
                continue
            partner[field] = line_to_update.account_id
