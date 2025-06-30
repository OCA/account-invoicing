To reconcile an invoice "in payment", the invoice payment reference must be the
payment transaction reference as it was used with the payment provider. That
reference is in the batch statement given by the payment provider and, during the
reconciliation, account move lines are searched on this reference.

The customer invoice gets the reference of its authorized or confirmed payment
transaction:

- when the invoice is posted, if the sale order is already paid online;
- when the payment is processed, if the invoice is already posted. A payment
  reference encoded manually is not replaced, nor is the one of an invoice secured
  with a hash.

The reference of a down payment is not used on the final invoice.

The transaction reference is also set when the journal is configured without
communication type (*None*).

If an invoice is paid with several transactions, only one reference is used.
