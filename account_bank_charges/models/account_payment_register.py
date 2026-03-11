from odoo import api, fields, models


class AccountPaymentRegister(models.TransientModel):
    """Propagate all_amount and bank_charges from the register wizard."""
    _inherit = 'account.payment.register'

    all_amount = fields.Monetary(
        currency_field='currency_id',
        string="All Amount",
        help="Total gross amount before bank charges"
    )
    bank_charges = fields.Monetary(
        currency_field='currency_id',
        related='journal_id.account_id.bank_charge',
        string="Bank Charges",
        readonly=False,
        help="Bank charge amount"
    )

    @api.onchange('all_amount', 'bank_charges')
    def _onchange_all_amount(self):
        for rec in self:
            if rec.all_amount:
                rec.amount = rec.all_amount - (rec.bank_charges or 0.0)

    def _create_payment_vals_from_wizard(self, batch_result):
        res = super()._create_payment_vals_from_wizard(batch_result)
        res['bank_charges'] = self.bank_charges
        res['all_amount'] = self.all_amount
        return res

    def _create_payment_vals_from_batch(self, batch_result):
        res = super()._create_payment_vals_from_batch(batch_result)
        res['bank_charges'] = self.bank_charges
        res['all_amount'] = self.all_amount
        return res