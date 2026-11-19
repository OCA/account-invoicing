Odoo now has a *Legal Notes* field on taxes, which is translatable and
printed on the invoices using the tax. It replaces the note that this
module used to add to tax groups.

In this version, the module only moves the existing tax group notes to
the legal notes of the taxes of each group when it is upgraded. If a tax
already has legal notes, the note of its group is added after them. The
module can be uninstalled afterwards.

The note is now defined per tax instead of per tax group, so an invoice
using several taxes of the same group prints the note once per tax.
