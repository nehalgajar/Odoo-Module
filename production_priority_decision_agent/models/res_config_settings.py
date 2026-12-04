# -*- coding: utf-8 -*-

from odoo import models, fields


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    use_ai_priority = fields.Boolean(
        string="Enable AI Priority Agent",
        config_parameter="ai.mo.priority.enabled"
    )
    ai_provider = fields.Selection(
        [
            ("openai", "OpenAI"),
            ("anthropic", "Anthropic"),
            ("gemini", "Google Gemini")
        ], string="AI Provider",
        config_parameter="ai.mo.priority.provider",
        default="openai"
    )
    ai_api_key = fields.Char(
        string="API Key",
        config_parameter="ai.mo.priority.api_key"
    )
    ai_model_name = fields.Selection(
        [
            ("gemini-2.5-flash", "Gemini 2.5 Flash"),
            ("gemini-3.1-pro-preview", "Gemini 3.1 Pro Preview"),
            ("gemini-1.5-flash", "Gemini 1.5 Flash"),
            ("gpt-4o", "GPT-4o"),
            ("claude-3-5-sonnet-20240620", "Claude 3.5 Sonnet")
        ], string="Model Name",
        config_parameter="ai.mo.priority.model",
        default="gemini-2.5-flash"
    )
    ai_temperature = fields.Float(
        string="Temperature",
        config_parameter="ai.mo.priority.temperature",
        default=0.2
    )
    ai_max_tokens = fields.Integer(
        string="Maximum Tokens",
        config_parameter="ai.mo.priority.max_tokens",
        default=4000
    )
    ai_prompt_template = fields.Char(
        string="Prompt Template",
        config_parameter="ai.mo.priority.prompt",
        default="You are an expert Production Planning Manager..."
    )
