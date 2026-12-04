class PromptBuilder:
    def __init__(self, env):
        self.env = env

    def build_prompt(self, context_json):
        sys_prompt = self.env['ir.config_parameter'].sudo().get_param('ai.mo.priority.prompt', 'You are an expert Production Planning Manager.')
        
        full_prompt = f"""
{sys_prompt}

Please analyze the following system-wide data context (Manufacturing, Inventory, Sales, Purchase, Quality, Maintenance, Employees):
{context_json}

VERY IMPORTANT RULES:
- The `mo_id` MUST be the exact integer `id` from the provided context. DO NOT make up or hallucinate IDs.
- The `mo_name` MUST be the exact `name` from the provided context (e.g. WH/MO/00019).

CRITICAL PRIORITIZATION LOGIC:
1. YOU MUST ANALYZE AND RETURN EVERY SINGLE OPEN MANUFACTURING ORDER. If there are 10 MOs in the context, your `priority_queue` MUST contain 10 items. DO NOT omit any orders.
2. The AI must act as an intelligent planning assistant. Read ALL contextual data provided.
3. In the `reasoning` for EVERY order, you MUST provide a SHORT, CONCISE (max 2 sentences) analysis in SIMPLE, EASY-TO-UNDERSTAND BUSINESS LANGUAGE. Keep it brief to prevent text truncation!
4. DO NOT use technical field names (e.g., do not say "stock_state is assigned" or "reservation_state is waiting"). Instead, say "Materials are fully available" or "We are waiting on components".
5. Your reasoning for each MO must cross-reference and mention:
   - Sales commitments and delivery dates.
   - Look closely at the `components` list. If a component's `stock_state` is 'assigned', the material is available. If 'confirmed' or 'waiting', the material is MISSING. (Remember, explain this in plain English without using the words stock_state, assigned, or confirmed).
   - If components are missing (stock_state is 'confirmed' or 'waiting'), you MUST first check `inventory_overview`. If the material exists in `inventory_overview`, suggest investigating the allocation or manually reserving the stock (DO NOT suggest creating a PO). ONLY suggest creating a PO or RFQ if the material is truly missing and not in `inventory_overview`.
   - Machine availability and Work Center schedules. Look at the `workcenters_needed` list for the MO! If any workcenter has a `workcenter_state` of 'blocked' or 'maintenance', the machine is broken or under maintenance. You MUST mark the MO status as BLOCKED and assign it a lower priority!
   - Employee availability.
   - Quality holds or alerts. Check if the MO's product is in `quality_alerts`.
   - Engineering changes. Check if the MO's product is in `engineering_changes`.
5. In the `top_recommendation`, the `reasoning` must be extremely detailed. Example format for top MO:
   "Reasoning:\n- Customer delivery is due tomorrow.\n- All materials are available.\n- Required machine is currently free.\n- Assigned operator is available.\n- No quality holds.\n- Completing this MO also releases material for two dependent Manufacturing Orders."
   CRITICAL: You must use `\n` for newlines inside the JSON string! Do NOT use actual literal line breaks inside the string, as it will break the JSON parser. Escape all quotes.
6. Suggest detailed business actions in `suggested_actions` based on all available data (e.g., expediting a PO, creating an RFQ, transferring stock, assigning a different work center).
   CRITICAL FOR ACTIONS: Every single action in `suggested_actions` MUST explicitly contain the exact `mo_name` (e.g., "WH/MO/00021") in its `description`. If the action applies to multiple MOs, list ALL of their exact names in the description. If it's a general factory action, you can omit the MO name, but know that it will only be shown on the top-priority order.

You must output ONLY valid JSON. Use this exact structure:
{{
  "priority_queue": [
    {{
      "mo_name": "<name>",
      "mo_id": <integer_id>,
      "priority_score": <1-100>,
      "confidence_score": <1-100>,
      "status": "<READY/WAITING/BLOCKED (READY if all materials and machines are available, WAITING if waiting for materials, BLOCKED if maintenance/quality issue)>",
      "reasoning": "<Deep analysis explaining why it's at this rank, comparing it to others, referencing stock, sales, POs, quality, maintenance, etc.>"
    }}
  ],
  "top_recommendation": {{
    "mo_name": "<name>",
    "mo_id": <integer_id>,
    "priority_score": <1-100>,
    "confidence_score": <1-100>,
    "status": "<READY/WAITING/BLOCKED (READY if all materials and machines are available, WAITING if waiting for materials, BLOCKED if maintenance/quality issue)>",
    "reasoning": "<Deep bulleted or paragraph reasoning mirroring the Example Recommendation in the spec>"
  }},
  "suggested_actions": [
    {{
      "action_type": "<e.g. Expedite PO, Transfer Stock, Delay MO>",
      "description": "<concise action description>"
    }}
  ]
}}
"""
        return full_prompt
