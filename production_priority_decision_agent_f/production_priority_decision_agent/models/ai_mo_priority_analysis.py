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
    def _get_response_parser(self):
        from ..services.response_parser import ResponseParser
        return ResponseParser(self.env)

    @api.model
    def action_cron_analyze_mo(self):
        analysis = self.create({"state": "analyzing"})
        try:
            # Build Context
            context_service = self._get_context_builder()
            context_json = context_service.build_context()
            
            import json
            context_data = json.loads(context_json)
            if not context_data.get("manufacturing_orders"):
                analysis.state = "error"
                analysis.error_message = "No open MOs to analyze."
                return
                
            analysis.raw_context = context_json

            # Call AI
            agent = self.env.ref("production_priority_decision_agent.my_ai_agent_id")
            # The prompt is handled by the system prompt of the agent. We just pass a basic prompt and context.
            prompt = "Please analyze the provided context according to your system prompt instructions."
            response = agent.get_direct_response(prompt=prompt, context_message=context_json)
            response_json = response[0] if response else "{}"
            
            analysis.raw_response = response_json

            # Parse Response
            parser_service = self._get_response_parser()
            parser_service.parse_and_store(analysis, response_json)

            analysis.state = "done"
        except Exception as e:
            analysis.state = "error"
            analysis.error_message = str(e)
