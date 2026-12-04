from odoo import models, fields

class AiMoPriorityAction(models.Model):
    _name = 'ai.mo.priority.action'
    _description = 'AI Suggested Business Action'
    _order = 'id asc'

    analysis_id = fields.Many2one('ai.mo.priority.analysis', string='Analysis', ondelete='cascade')
    recommendation_id = fields.Many2one('ai.mo.priority.recommendation', string='Recommendation', ondelete='cascade')
    
    action_type = fields.Char('Action Type')
    description = fields.Text('Description')
    target_model = fields.Char('Target Model')
    target_id = fields.Integer('Target ID')
