# -*- coding: utf-8 -*-

from odoo import models, fields, api


class AiMoPriorityAnalysis(models.Model):
    _name = "ai.mo.priority.analysis"
    _description = "AI MO Priority Analysis"
    _order = "create_date desc"

    name = fields.Char(
        "Analysis Reference",
        required=True,
        copy=False,
        readonly=True,
        default="New"
    )
    state = fields.Selection([
        ("draft", "Draft"),
        ("analyzing", "Analyzing"),
        ("done", "Done"),
        ("error", "Error")
    ],
        string="Status",
        default="draft", 
        readonly=True
    )
    recommendation_ids = fields.One2many(
        "ai.mo.priority.recommendation",
        "analysis_id",
        string="Recommendations"
    )
    action_ids = fields.One2many(
        "ai.mo.priority.action",
        "analysis_id",
        string="Suggested Actions"
    )
    raw_context = fields.Text(
        "Raw Context",
        readonly=True
    )
    raw_response = fields.Text(
        "Raw Response",
        readonly=True
    )
    error_message = fields.Text(
        "Error Message",
        readonly=True
    )
    
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code(
                    "ai.mo.priority.analysis"
                ) or "New"
        return super().create(vals_list)

    def action_view_recommendations(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Recommendations",
            "view_mode": "list,form",
            "res_model": "ai.mo.priority.recommendation",
            "domain": [("analysis_id", "=", self.id)],
            "context": {"default_analysis_id": self.id},
        }

    @api.model
    def _get_context_builder(self):
        from ..services.context_builder import ContextBuilder
        return ContextBuilder(self.env)

    @api.model
    def _get_prompt_builder(self):
        from ..services.prompt_builder import PromptBuilder
        return PromptBuilder(self.env)

    def _get_ai_service(self):
        from ..services.ai_service import AiService
        return AiService(self.env)

    def _get_response_parser(self):
        from ..services.response_parser import ResponseParser
        return ResponseParser(self.env)
