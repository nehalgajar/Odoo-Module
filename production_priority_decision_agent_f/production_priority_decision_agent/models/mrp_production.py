# -*- coding: utf-8 -*-

from odoo import models, fields, api


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    ai_recommendation_ids = fields.One2many(
        "ai.mo.priority.recommendation",
        "production_id",
        string="AI Recommendations"
    )
    ai_feedback_ids = fields.One2many(
        "ai.mo.priority.feedback",
        "production_id",
        string="Decision History"
    )
    ai_recommendation_count = fields.Integer(
        string="AI Recommendation Count",
        compute="_compute_ai_counts"
    )
    ai_feedback_count = fields.Integer(
        string="Decision History Count",
        compute="_compute_ai_counts"
    )

    @api.depends("ai_recommendation_ids", "ai_feedback_ids")
    def _compute_ai_counts(self):
        for record in self:
            record.ai_recommendation_count = len(record.ai_recommendation_ids)
            record.ai_feedback_count = len(record.ai_feedback_ids)

    def action_view_ai_recommendations(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "AI Recommendations",
            "view_mode": "list,form",
            "res_model": "ai.mo.priority.recommendation",
            "domain": [("production_id", "=", self.id)],
            "context": {"default_production_id": self.id},
        }

    def action_view_ai_history(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Decision History",
            "view_mode": "list,form",
            "res_model": "ai.mo.priority.feedback",
            "domain": [("production_id", "=", self.id)],
            "context": {"default_production_id": self.id},
        }
