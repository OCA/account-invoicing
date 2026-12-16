Add a "Revert Credit Note" button on posted customer credit notes, so a
credit note posted by mistake can be reverted from its form. The reversal
wizard labels are adapted accordingly ("Reversal reason" and "Reverse and
Create Invoice/Credit Note").

The reversal of a credit note is a customer invoice, so it counts as an
invoice in the sales order and restores the invoiced quantity.

In Odoo 20.0 the core already turns the reversal of a credit note into a
customer invoice, so the module no longer overrides the reversal and only
provides the button and the wizard labels.
