# -*- coding: utf-8 -*-

from odoo import models, fields, api


class AiMoPriorityDashboard(models.TransientModel):
    _name = "ai.mo.priority.dashboard"
    _description = "Priority Dashboard"

    name = fields.Char(default="Dashboard")

    # Top Priority
    top_recommendation_id = fields.Many2one(
        "ai.mo.priority.recommendation",
        string="Top Recommendation"
    )
    top_mo = fields.Char(
        related="top_recommendation_id.production_id.name",
        string="Top MO"
    )
    top_product = fields.Char(
        related="top_recommendation_id.product_id.name",
        string="Product"
    )
    top_score = fields.Integer(
        related="top_recommendation_id.priority_score",
        string="Score"
    )
    top_confidence = fields.Integer(
        related="top_recommendation_id.confidence_score",
        string="Confidence"
    )
    top_status = fields.Char(
        related="top_recommendation_id.status",
        string="Status"
    )
    top_reasoning = fields.Text(
        related="top_recommendation_id.reasoning",
        string="Reason"
    )

    # Queues and Data
    queue_ids = fields.Many2many(
        "ai.mo.priority.recommendation",
        relation="ai_dashboard_queue_rel"
    )
    action_ids = fields.Many2many(
        "ai.mo.priority.action",
        relation="ai_dashboard_action_rel"
    )
    alert_ids = fields.Many2many(
        "ai.mo.priority.recommendation",
        relation="ai_dashboard_alert_rel"
    )
    
    # Overview Stats
    stat_open_mos = fields.Integer(
        string="Open MOs",
    )
    stat_ready_mos = fields.Integer(
        string="Ready MOs",
    )
    stat_waiting_mat = fields.Integer(
        string="Waiting Materials",
    )
    stat_today_analysis = fields.Integer(
        string="Today\"s Analysis",
    )
    stat_pending_approvals = fields.Integer(
        string="Pending Approvals",
    )
    stat_completed = fields.Integer(
        string="Completed",
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        
        latest_analysis = self.env["ai.mo.priority.analysis"].search(
            [
                ("state", "=", "done")
            ],
            limit=1, order="create_date desc"
        )
        if latest_analysis:
            recommendations = self.env["ai.mo.priority.recommendation"].search(
                [
                    ("analysis_id", "=", latest_analysis.id)
                ], order="rank asc")
            if recommendations:
                res["top_recommendation_id"] = recommendations[0].id
                res["queue_ids"] = [(6, 0, recommendations.ids)]
                res["alert_ids"] = [(6, 0, recommendations.filtered(
                    lambda r: r.risks or r.warnings).ids)
                ]
                
            actions = self.env["ai.mo.priority.action"].search(
                [
                    ("analysis_id", "=", latest_analysis.id)
                ])
            res["action_ids"] = [(6, 0, actions.ids)]
            
        res["stat_open_mos"] = self.env["mrp.production"].search_count(
            [
                ("state", "in", ["draft", "confirmed", "progress"])
            ])
        res["stat_ready_mos"] = self.env["mrp.production"].search_count(
            [
                ("reservation_state", "=", "assigned")
            ])
        res["stat_waiting_mat"] = self.env["mrp.production"].search_count(
            [
                ("reservation_state", "=", "waiting")
            ])
        
        today = fields.Date.today()
        res["stat_today_analysis"] = self.env["ai.mo.priority.analysis"].search_count(
            [
                ("create_date", ">=", today)
            ])
        res["stat_pending_approvals"] = self.env["ai.mo.priority.recommendation"].search_count(
            [
                ("state", "=", "pending")
            ])
        res["stat_completed"] = self.env["ai.mo.priority.feedback"].search_count([])
        
        return res

    def action_approve_top(self):
        if self.top_recommendation_id:
            self.top_recommendation_id.action_approve()
        return self._reload()

    def action_reject_top(self):
        if self.top_recommendation_id:
            self.top_recommendation_id.action_reject()
        return self._reload()

    def action_view_analysis(self):
        if self.top_recommendation_id:
            return {
                "type": "ir.actions.act_window",
                "name": "MO Priorities",
                "view_mode": "tree,form",
                "res_model": "ai.mo.priority.recommendation",
                "domain": [("analysis_id", "=", self.top_recommendation_id.analysis_id.id)],
                "context": {"create": False}
            }

    @api.model
    def get_dashboard_data(self):
        analysis = self.env["ai.mo.priority.analysis"].search(
            [
                ("state", "=", "done")
            ], limit=1, order="create_date desc")
        
        data = {
            "stats": {
                "open_mos": self.env["mrp.production"].search_count(
                    [
                        ("state", "in", ["draft", "confirmed", "progress"])
                    ]),
                "ready_mos": self.env["mrp.production"].search_count(
                    [
                        ("state", "=", "confirmed"),
                        ("reservation_state", "=", "assigned")
                    ]),
                "waiting_mat": self.env["mrp.production"].search_count(
                    [
                        ("state", "=", "confirmed"),
                        ("reservation_state", "!=", "assigned")
                    ]),
                "quality_hold": 0,
                "maint_conflict": 0
            },
            "top_rec": None,
            "queue": [],
            "actions": [],
            "alerts": [],
            "summary": {
                "today_analysis": self.env["ai.mo.priority.analysis"].search_count(
                    [
                        ("create_date", ">=", fields.Date.today())
                    ]),
                "pending_approvals": self.env["ai.mo.priority.recommendation"].search_count(
                    [
                        ("state", "=", "pending")
                    ]) if "state" in self.env["ai.mo.priority.recommendation"]._fields else 1
            }
        }
        
        if analysis:
            top = self.env["ai.mo.priority.recommendation"].search(
                [
                    ("analysis_id", "=", analysis.id),
                    ("rank", "=", 1)
                ], limit=1)
            if top and top.production_id:
                reasoning = top.reasoning or ""
                reasons_list = []
                if "**ReasonsList:**" in reasoning:
                    rl = reasoning.split("**ReasonsList:**")[1].split("\n")[0].strip()
                    if rl:
                        reasons_list = rl.split("|||")
                
                data["top_rec"] = {
                    "name": top.production_id.name,
                    "product": top.production_id.product_id.display_name,
                    "date": str(top.production_id.date_start)[:10] if top.production_id.date_start else "Soon",
                    "score": top.priority_score,
                    "confidence": top.confidence_score,
                    "status": top.status,
                    "reasons_list": reasons_list,
                    "reasoning": top.reasoning,
                    "delay_impact": reasoning.split("**Delay Impact:**")[1].split("\n")[0].strip() if "**Delay Impact:**" in reasoning else ""
                }
                
            queue = self.env["ai.mo.priority.recommendation"].search(
                [
                    ("analysis_id", "=", analysis.id)
                ], order="rank asc", limit=10)
            for item in queue:
                if item.production_id:
                    reasoning = item.reasoning or ""
                    reasons_list = []
                    if "**ReasonsList:**" in reasoning:
                        rl = reasoning.split("**ReasonsList:**")[1].split("\n")[0].strip()
                        if rl:
                            reasons_list = rl.split("|||")
                    data["queue"].append({
                        "id": item.id,
                        "mo_id": item.production_id.id,
                        "rank": item.rank,
                        "name": item.production_id.name,
                        "product": item.production_id.product_id.display_name,
                        "score": item.priority_score,
                        "confidence": item.confidence_score,
                        "status": item.status,
                        "reasons_list": reasons_list,
                        "reasoning": item.reasoning
                    })
            
            actions = self.env["ai.mo.priority.action"].search(
                [
                    ("analysis_id", "=", analysis.id)
                ], limit=5
            )
            for action in actions:
                data["actions"].append({
                    "type": action.action_type,
                    "desc": action.description
                })
            
            # Stock Priority Suggestions for Missing Components
            for item in queue:
                mo = item.production_id
                if not mo:
                    continue
                for move in mo.move_raw_ids:
                    # Check if stock is genuinely missing (not just unreserved)
                    is_missing = move.state in ('draft', 'confirmed', 'waiting', 'partially_available')
                    if is_missing and hasattr(move.product_id, 'virtual_available'):
                        if move.product_id.virtual_available >= move.product_uom_qty:
                            is_missing = False
                            
                    if is_missing:
                        if 'purchase.order' in self.env:
                            pos = self.env['purchase.order'].search([
                                ('state', 'in', ['draft', 'sent', 'to approve', 'purchase', 'done']),
                                ('order_line.product_id', '=', move.product_id.id)
                            ])
                            if pos:
                                po_names = ", ".join(pos.mapped('name'))
                                data["actions"].append({
                                    "type": "RFQ/PO Info",
                                    "desc": f"Existing PO(s) [{po_names}] for missing component {move.product_id.display_name} in {mo.name}"
                                })
                            else:
                                data["actions"].append({
                                    "type": "Create RFQ",
                                    "desc": f"Create RFQ for missing component {move.product_id.display_name} for {mo.name}"
                                })
                        else:
                            data["actions"].append({
                                "type": "Create Purchase",
                                "desc": f"Create Purchase for missing component {move.product_id.display_name} for {mo.name}"
                            })
                    
        return data

    def _reload(self):
        return {
            "type": "ir.actions.client",
            "tag": "reload",
        }
