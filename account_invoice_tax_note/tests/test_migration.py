# Copyright 2026 ForgeFlow S.L.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html)

from pathlib import Path

from psycopg2.extras import Json

from odoo.modules.module import load_script

from odoo.addons.base.tests.common import BaseCommon

SCRIPT = Path(__file__).parents[1] / "migrations/20.0.1.0.0/post-migration.py"


class TestMigration(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.script = load_script(str(SCRIPT), "account_invoice_tax_note_migration")
        # The field was removed in 20.0, but its column exists during the upgrade
        cls.env.cr.execute(
            "ALTER TABLE account_tax_group ADD COLUMN IF NOT EXISTS report_note jsonb"
        )
        cls.country = cls.env.ref("base.be")
        cls.tax_group = cls.env["account.tax.group"].create(
            {"name": "Test group", "country_id": cls.country.id}
        )
        cls.tax = cls._create_tax("Test tax 1")

    @classmethod
    def _create_tax(cls, name, **vals):
        return cls.env["account.tax"].create(
            {
                "name": name,
                "amount": 21,
                "country_id": cls.country.id,
                "tax_group_id": cls.tax_group.id,
                **vals,
            }
        )

    def _migrate(self, report_note=None):
        self.env.flush_all()
        self.env.cr.execute(
            "UPDATE account_tax_group SET report_note = %s WHERE id = %s",
            (report_note and Json(report_note), self.tax_group.id),
        )
        self.script.migrate(self.env.cr, "19.0.1.0.0")
        self.env.invalidate_all()

    def _get_legal_notes(self, tax):
        self.env.cr.execute(
            "SELECT invoice_legal_notes FROM account_tax WHERE id = %s", (tax.id,)
        )
        return self.env.cr.fetchone()[0]

    def test_copy_note_to_all_taxes(self):
        inactive_tax = self._create_tax("Test tax 2", active=False)
        self._migrate({"en_US": "Goods & services\nArt. 1", "fr_FR": "Biens\nArt. 1"})
        for tax in self.tax | inactive_tax:
            with self.subTest(tax=tax.name):
                self.assertEqual(
                    self._get_legal_notes(tax),
                    {
                        "en_US": "<p>Goods &amp; services<br>Art. 1</p>",
                        "fr_FR": "<p>Biens<br>Art. 1</p>",
                    },
                )

    def test_append_to_existing_legal_note(self):
        self.tax.invoice_legal_notes = "<p>Legal note</p>"
        expected = {
            "en_US": "<p>Legal note</p><p>Group note</p>",
            "fr_FR": "<p>Legal note</p><p>Note du groupe</p>",
        }
        # The second run must not append the same note again
        for run in (1, 2):
            with self.subTest(run=run):
                self._migrate({"en_US": "Group note", "fr_FR": "Note du groupe"})
                self.assertEqual(self._get_legal_notes(self.tax), expected)

    def test_group_without_note(self):
        self.tax.invoice_legal_notes = "<p>Legal note</p>"
        for report_note in (None, {"en_US": " \n"}):
            with self.subTest(report_note=report_note):
                self._migrate(report_note)
                self.assertEqual(
                    self._get_legal_notes(self.tax), {"en_US": "<p>Legal note</p>"}
                )

    def test_delete_obsolete_views(self):
        view = self.env["ir.ui.view"].create(
            {
                "name": "account.tax.group.form.inherit",
                "model": "account.tax.group",
                "inherit_id": self.env.ref("account.view_tax_group_form").id,
                "arch": "<data/>",
            }
        )
        self.env["ir.model.data"].create(
            {
                "module": "account_invoice_tax_note",
                "name": "view_tax_group_form_inherit",
                "model": "ir.ui.view",
                "res_id": view.id,
            }
        )
        self._migrate()
        self.assertFalse(view.exists())
