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

            # Call AI
            agent = self.env.ref("production_priority_decision_agent.my_ai_agent_id")
            prompt = "Please analyze the provided context according to your system prompt instructions."
            response = agent.get_direct_response(prompt=prompt, context_message=context_json)
            response_json = response[0] if response else "{}"
            
            analysis.raw_response = response_json

            # Parse Response
            parser_service = self.env["ai.mo.priority.analysis"]._get_response_parser()
            parser_service.parse_and_store(analysis, response_json)

            analysis.state = "done"
        except Exception as e:
            analysis.state = "error"
            analysis.error_message = str(e)
            raise UserError(f"Analysis Failed: {str(e)}")

        # Reload the Dashboard to show the new results
        return {"type": "ir.actions.act_window_close"}
