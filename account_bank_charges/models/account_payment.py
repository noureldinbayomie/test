from odoo import api, fields, models


class AccountPayment(models.Model):
    _inherit = "account.payment"

    all_amount = fields.Monetary(
        currency_field='currency_id',
        string="All Amount",
        help="Total gross amount before bank charges deduction"
    )

    bank_charges = fields.Monetary(
        currency_field='currency_id',
        string="Bank Charges"
    )

    custom_account_id = fields.Many2one(
        'account.account',
        string="Custom Counterpart Account"
    )


    # ---------------------------------------------------------
    # Onchange logic
    # ---------------------------------------------------------

    @api.onchange('all_amount', 'bank_charges')
    def _onchange_all_amount(self):
        for rec in self:
            if rec.all_amount:
                rec.amount = rec.all_amount - (rec.bank_charges or 0.0)

    @api.onchange('amount')
    def _onchange_amount(self):
        for rec in self:
            if rec.amount and not rec.all_amount:
                rec.all_amount = rec.amount + (rec.bank_charges or 0.0)

    # ---------------------------------------------------------
    # Helper
    # ---------------------------------------------------------

    @staticmethod
    def _set_line_balance(line, balance):
        """
        Normalize move line for Odoo 18
        """
        line.pop('debit', None)
        line.pop('credit', None)
        line['balance'] = balance
        line['amount_currency'] = balance
        return line

    # ---------------------------------------------------------
    # Move line generation
    # ---------------------------------------------------------

    def _prepare_move_line_default_vals(self, write_off_line_vals=None, force_balance=None):

        # if no special logic → default behaviour
        if not self.all_amount:
            return super()._prepare_move_line_default_vals(
                write_off_line_vals=write_off_line_vals,
                force_balance=force_balance
            )

        net = self.all_amount - (self.bank_charges or 0.0)

        # temporarily set payment amount
        original_amount = self.amount
        self.amount = net

        res = super()._prepare_move_line_default_vals(
            write_off_line_vals=write_off_line_vals,
            force_balance=force_balance
        )

        self.amount = original_amount

        company_currency = self.company_id.currency_id
        payment_currency = self.currency_id

        if payment_currency != company_currency:
            rate = self.env['res.currency']._get_conversion_rate(
                payment_currency,
                company_currency,
                self.company_id,
                self.date
            )
        else:
            rate = 1.0

        net_balance = net * rate
        charges_balance = (self.bank_charges or 0.0) * rate
        total_balance = self.all_amount * rate

        liquidity_account_id = self.journal_id.default_account_id.id

        counterpart_account = (
            self.custom_account_id.id
            if self.custom_account_id
            else None
        )

        # ---------------------------------------------------------
        # Fix existing lines
        # ---------------------------------------------------------

        for line in res:

            current_balance = (
                line.get('balance')
                or line.get('debit', 0.0)
                or -line.get('credit', 0.0)
                or 0.0
            )

            is_debit = current_balance >= 0

            if line.get('account_id') == liquidity_account_id:

                # liquidity line
                balance = net_balance if is_debit else -net_balance
                self._set_line_balance(line, balance)

            else:

                # counterpart line
                balance = -total_balance if not is_debit else total_balance
                self._set_line_balance(line, balance)

                if counterpart_account:
                    line['account_id'] = counterpart_account

        # ---------------------------------------------------------
        # Add bank charges line
        # ---------------------------------------------------------

        if self.bank_charges:

            label = ''.join(x[1] for x in self._get_aml_default_display_name_list())

            if self.payment_type == 'inbound':
                balance = charges_balance
            else:
                balance = -charges_balance

            res.append({
                'name': f"{label} - Bank Charges",
                'date': self.date,
                'partner_id': self.partner_id.id,
                'account_id': self.journal_id.account_id.id,
                'journal_id': self.journal_id.id,
                'currency_id': self.currency_id.id,
                'balance': balance,
                'amount_currency': balance,
            })
        return res