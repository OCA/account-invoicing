This module extends the invoice QR code functionality by allowing the logo displayed in invoice QR codes to be configured on a per-company basis.

The module provides four options:
- **Odoo Logo** – Keeps the default Odoo logo.
- **Company Logo** – Uses the company's standard logo.
- **No Logo** – Removes the logo from the QR code.
- **Custom Logo** – Replaces the Odoo logo with a separately uploaded custom logo.

The configuration is available in both the invoicing/accounting settings and the document layout configuration. All settings are company-dependent, allowing each company to configure its own invoice QR code logo independently.

**Note**
The default behavior remains unchanged. The Odoo logo is displayed unless another option is explicitly selected. The Company Logo option uses the logo configured on the company, while custom logos are stored separately for each company.
