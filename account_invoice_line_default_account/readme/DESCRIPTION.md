When entering sales or purchase invoices directly, the user has to
select an account which will be used as a counterpart in the generated
move lines. Each supplier will mostly be linked to one account. For
instance when ordering paper from a supplier that deals in paper, the
counterpart account will mostly be something like 'office expenses'. The
same principle has been applied for customers. This module will add a
default counterpart expense and income account to a partner, comparable
to the similiar field in product. When an invoice is entered, withouth a
product, the field from partner will be used as default. Also when an
account is entered on an invoice line (not automatically selected for a
product), the account will be automatically linked to the partner as
default expense or income account, unless explicitly disabled in the
partner record.

The partner default account takes precedence over the account Odoo
proposes from the partner's invoice history; on a line with a product,
the product's account still wins. The line gets the default taxes of
that account, as with any account Odoo puts on a line without product.
The default accounts are company-dependent: each company of the
invoice reads and learns its own value.
