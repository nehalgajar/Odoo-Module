from odoo import models
from odoo.exceptions import UserError

class AnalyzeMoWizard(models.TransientModel):
    _name = "analyze.mo.wizard"
    _description = "Analyze MO Wizard"

    def action_analyze(self):
        analysis = self.env["ai.mo.priority.analysis"].create(
            {"state": "analyzing"}
        )
        try:
            # Build Context
            context_service = self.env["ai.mo.priority.analysis"]._get_context_builder()
            context_json = context_service.build_context()
            
            import json
            context_data = json.loads(context_json)
            if not context_data.get("manufacturing_orders"):
                raise UserError(
                    "There are no Open Manufacturing Orders (" \
                    "Draft, Confirmed, or In Progress) for the AI to analyze."
                )
                
            analysis.raw_context = context_json

            # Build Prompt
            prompt_service = self.env["ai.mo.priority.analysis"]._get_prompt_builder()
            prompt = prompt_service.build_prompt(context_json)

            # Call AI
            ai_service = self.env["ai.mo.priority.analysis"]._get_ai_service()
            response_json = ai_service.call_ai(prompt)
            analysis.raw_response = response_json

            # Parse Response
            parser_service = self.env["ai.mo.priority.analysis"]._get_response_parser()
            parser_service.parse_and_store(analysis, response_json)

            analysis.state = "done"
        except Exception as e:
            raise UserError(f"AI Analysis Failed: {str(e)}")

        # Reload the Dashboard to show the new results
        return {"type": "ir.actions.act_window_close"}
