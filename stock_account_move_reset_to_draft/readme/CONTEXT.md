In Odoo 19, posting a vendor bill can change the value of its related
stock receipt when the bill price differs from the purchase order price.
Resetting that bill to draft does not restore the receipt's value by
default, leaving inventory valued at the old bill price.

Imagine international business settings where exchange rates are updated
daily; this can leave an incorrect inventory value. For example, if
goods are received on April 17th and the vendor bill is processed on
April 18th with a different exchange rate, resetting the bill should
also restore the stock receipt's value while the goods remain in stock.
