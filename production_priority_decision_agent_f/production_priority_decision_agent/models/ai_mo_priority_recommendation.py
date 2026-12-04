# -*- coding: utf-8 -*-

from odoo import models, fields, api


class AiMoPriorityRecommendation(models.Model):
    _name = "ai.mo.priority.recommendation"
    _description = "AI MO Priority Recommendation"
    _order = "rank asc, priority_score desc"

    analysis_id = fields.Many2one(
        "ai.mo.priority.analysis",
        string="Analysis",
        required=True,
        ondelete="cascade"
    )
    production_id = fields.Many2one(
        "mrp.production",
        string="Manufacturing Order",
        required=True
    )
    product_id = fields.Many2one(
        "product.product",
        related="production_id.product_id",
        string="Product",
        store=True
    )
    rank = fields.Integer(
        string="Rank"
    )
    priority_score = fields.Integer(
        string="Priority Score"
    )
    confidence_score = fields.Integer(
        string="Confidence (%)"
    )
    status = fields.Char(
        string="Status",
        help="Status from AI perspective (e.g., READY, WAITING)"
    )
    reasoning = fields.Text(
        string="Reasoning"
    )
    business_impact = fields.Text(
        string="Business Impact"
    )
    risks = fields.Text(
        string="Risks"
    )
    warnings = fields.Text(
        string="Warnings"
    )
    is_top_recommendation = fields.Boolean(
        string="Top Recommendation",
        compute="_compute_is_top",
        store=True
    )
    state = fields.Selection([
        ("pending", "Pending Approval"),
        ("approved", "Approved"),
        ("rejected", "Rejected")
    ], string="Feedback State", default="pending")

    @api.depends("rank")
    def _compute_is_top(self):
        for rec in self:
            rec.is_top_recommendation = (rec.rank == 1)

    def action_approve(self):
        self.ensure_one()
        self.state = "approved"
        self.env["ai.mo.priority.feedback"].create({
            "recommendation_id": self.id,
            "decision": "approved",
            "user_id": self.env.user.id
        })

    def action_reject(self):
        self.ensure_one()
        self.state = "rejected"
        self.env["ai.mo.priority.feedback"].create({
            "recommendation_id": self.id,
            "decision": "rejected",
            "user_id": self.env.user.id
        })
