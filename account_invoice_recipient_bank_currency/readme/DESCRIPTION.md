This module computes the 'Recipient Bank' field on invoices considering
the move's company and currency. It's useful for managing bank details
in different currencies.

Since 20.0, the currency of the bank accounts is no longer in the
standard: this module adds it back. When the account proposed by the
standard is in another currency than the invoice, an account in the
invoice currency, or without currency, is proposed instead.
