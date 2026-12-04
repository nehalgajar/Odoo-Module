# -*- coding: utf-8 -*-
 
from odoo import models, fields


class AiMoPriorityFeedback(models.Model):
    _name = "ai.mo.priority.feedback"
    _description = "AI Priority Decision Feedback"
    _order = "create_date desc"

    recommendation_id = fields.Many2one(
        "ai.mo.priority.recommendation",
        string="Recommendation",
        required=True,
        ondelete="cascade"
    )
    production_id = fields.Many2one(
        "mrp.production",
        related="recommendation_id.production_id",
        string="Manufacturing Order",
        store=True
    )
    decision = fields.Selection(
        [
            ("approved", "Approved"),
            ("rejected", "Rejected")
        ],
        string="Decision",
        required=True
    )
    feedback_notes = fields.Text(
        string="Feedback Notes"
    )
    user_id = fields.Many2one(
        "res.users",
        string="Manager",
        default=lambda self: self.env.user
    )
