## 18.0.1.0.0

- Migration to 18.0.
- The job channel is renamed from `root.Invoice Open Job` to
  `root.account_invoice_validation_queued`, the name documented since
  13.0. Rename it in the `channels` of your queue job configuration, or
  the validation jobs fall back to the `root` channel capacity.
