from odoo import models, fields, api, _

class AccountAccount(models.Model):
    """Added custom field account_account to add the bank charges"""
    _inherit = "account.account"

    bank_charge = fields.Monetary(currency_field='currency_id',
                                  string="Bank Charge",
                                  help="Bank charge amount")

    # planner_company = fields.Boolean(string="Planner Company", compute="_compute_planner_company", store=True)
    #
    # @api.depends('company_id')
    # def _compute_planner_company(self):
    #     for order in self:
    #         order.planner_company = order.company_id.id == 47
