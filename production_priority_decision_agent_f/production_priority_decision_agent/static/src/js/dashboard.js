/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, onWillStart, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

export class AIDashboard extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            top_rec: null,
            queue: [],
            stats: {},
            actions: [],
            activeTab: 'dashboard'
        });

        onWillStart(async () => {
            await this.loadData();
        });
    }

    setTab(tab) {
        this.state.activeTab = tab;
    }

    getActionsForMO(item, index) {
        if (!this.state.actions) return [];
        return this.state.actions.filter(a => {
            if (!a.desc) return false;
            if (a.desc.includes(item.name)) return true;
            if (a.desc.includes('WH/MO/') || a.desc.includes('MO-') || a.desc.includes(item.name.split('/')[0])) return false;
            return index === 0;
        });
    }

    async loadData() {
        try {
            const result = await this.orm.call("ai.mo.priority.dashboard", "get_dashboard_data", []);
            this.state.top_rec = result.top_rec;
            this.state.queue = result.queue;
            this.state.stats = result.stats;
            this.state.actions = result.actions || [];
        } catch (error) {
            console.error("Failed to load dashboard data", error);
        }
    }

    async runAnalysis() {
        await this.action.doAction('production_priority_decision_agent.action_analyze_mo_wizard', {
            onClose: () => {
                this.loadData();
            }
        });
    }

    openMO(moId) {
        if (!moId) return;
        this.action.doAction({
            type: 'ir.actions.act_window',
            res_model: 'mrp.production',
            res_id: parseInt(moId),
            views: [[false, 'form']],
            target: 'current'
        });
    }
}
AIDashboard.template = "production_priority_decision_agent.DashboardMain";
registry.category("actions").add("ai_priority_client_action", AIDashboard);
