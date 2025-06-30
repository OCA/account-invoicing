# Copyright 2025 BCIM - Jacques-Etienne Baudoux <je@bcim.be>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import models


class PaymentTransaction(models.Model):
    _inherit = "payment.transaction"

    def _is_payment_reference_of(self, invoice):
        """Whether the invoice must get the reference of this transaction

        Odoo links the transaction of a down payment to the final invoice too, as
        long as its payment is not reconciled. So ignore a transaction when the other
        invoices having its reference already use its whole amount.
        """
        self.ensure_one()
        # The states for which Odoo considers the sale order as paid
        if self.state not in ("authorized", "done"):
            return False
        other_invoices = (self.invoice_ids - invoice).filtered(
            lambda inv: inv.state == "posted"
            and inv.payment_state != "reversed"
            and inv.payment_reference == self.reference
        )
        used_amount = sum(other_invoices.mapped("amount_total"))
        return (
            not other_invoices
            or self.currency_id.compare_amounts(used_amount, self.amount) < 0
        )

    def _post_process(self):
        res = super()._post_process()
        self._set_payment_reference_on_posted_invoices()
        return res

    def _set_payment_reference_on_posted_invoices(self):
        """Set the reference on the invoices posted before being paid online

        A reference encoded manually or coming from another transaction is kept.
        """
        for tx in self:
            for invoice in tx.invoice_ids:
                if (
                    invoice.state == "posted"
                    and invoice.move_type == "out_invoice"
                    # The label of the journal items can't change anymore
                    and not invoice.inalterable_hash
                    # The reconciliation also searches on the invoice number
                    and invoice.name != tx.reference
                    and invoice._has_standard_payment_reference()
                    and tx._is_payment_reference_of(invoice)
                ):
                    invoice.payment_reference = tx.reference
