# Copyright 2026 ForgeFlow S.L.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html)

from psycopg2.extras import Json

from odoo import SUPERUSER_ID, api
from odoo.tools import html_sanitize, is_html_empty, plaintext2html
from odoo.tools.mail import html_to_inner_content

OBSOLETE_VIEWS = [
    "account_invoice_tax_note.view_tax_group_tree_inherit",
    "account_invoice_tax_note.view_tax_group_form_inherit",
    "account_invoice_tax_note.report_invoice_document_inherit",
]


def _contains(legal_note, note):
    """Whether the text of ``note`` is already in ``legal_note``, ignoring markup"""
    legal_text, text = (
        f" {' '.join(html_to_inner_content(html).split())} "
        for html in (legal_note, note)
    )
    return text in legal_text


def _merge(legal_notes, notes):
    """Append the group notes to the legal notes of a tax, as 19.0 printed both.

    :param legal_notes: {lang: html}, non-empty values only, can be empty
    :param notes: {lang: html}, non-empty values only, at least one
    """
    legal_en = legal_notes.get("en_US", "")
    note_en = notes.get("en_US") or next(iter(notes.values()))
    in_english = _contains(legal_en, note_en)
    result = {}
    for lang in {"en_US": None, **legal_notes, **notes}:
        # "_fr_FR" holds the not yet confirmed translation of "fr_FR"
        note = notes.get(lang.removeprefix("_"), note_en)
        legal_note = legal_notes.get(lang, legal_en)
        if lang not in legal_notes and note_en in legal_note:
            result[lang] = legal_note.replace(note_en, note)
        elif (in_english and lang in legal_notes) or _contains(legal_note, note):
            result[lang] = legal_note
        else:
            result[lang] = legal_note + note
    return result


def _migrate_notes(cr):
    cr.execute(
        """
        SELECT tax.id, tax_group.report_note, tax.invoice_legal_notes
        FROM account_tax tax
        JOIN account_tax_group tax_group ON tax_group.id = tax.tax_group_id
        WHERE tax_group.report_note IS NOT NULL
        """
    )
    for tax_id, report_note, invoice_legal_notes in cr.fetchall():
        # Sanitized as the ORM does, to be comparable with the existing notes
        notes = {
            lang: str(html_sanitize(plaintext2html(text.strip(), "p", False)))
            for lang, text in report_note.items()
            if text and text.strip()
        }
        if not notes:
            continue
        legal_notes = {
            lang: html
            for lang, html in (invoice_legal_notes or {}).items()
            if not is_html_empty(html)
        }
        cr.execute(
            "UPDATE account_tax SET invoice_legal_notes = %s WHERE id = %s",
            (Json(_merge(legal_notes, notes)), tax_id),
        )


def _delete_obsolete_views(cr):
    """Delete the views using the removed field before the next modules are loaded,
    as they would be combined when validating the views of those modules.
    """
    env = api.Environment(cr, SUPERUSER_ID, {"cascade_unlink_views": True})
    # Also by key, to include the website-specific copies of the report
    views = (
        env["ir.ui.view"]
        .with_context(active_test=False)
        .search([("key", "in", OBSOLETE_VIEWS)])
    )
    for xmlid in OBSOLETE_VIEWS:
        views |= env.ref(xmlid, raise_if_not_found=False) or views
    views.unlink()


def migrate(cr, version):
    if not version:
        return
    _migrate_notes(cr)
    _delete_obsolete_views(cr)
