from datetime import date

class StandardPriorityEngine:
    def __init__(self, env):
        self.env = env

    def run_analysis(self, analysis_record):
        mos = self.env['mrp.production'].search([('state', 'in', ['draft', 'confirmed', 'progress'])])
        if not mos:
            raise ValueError("No open Manufacturing Orders found.")
            
        recommendations = []
        actions = []
        
        for mo in mos:
            score = 50
            confidence = 100
            status = 'READY'
            reasonings = []
            mo_actions = []

            # Check Materials
            missing_components = []
            for move in mo.move_raw_ids:
                if move.state in ('draft', 'confirmed', 'waiting', 'partially_available'):
                    missing_components.append(move.product_id)

            if missing_components:
                status = 'WAITING'
                score -= 20
                reasonings.append(f"Waiting on {len(missing_components)} components.")
                
                # PO Check
                if 'purchase.order' in self.env:
                    arriving_today = False
                    for comp in missing_components:
                        po = self.env['purchase.order'].search([
                            ('state', 'in', ['draft', 'sent', 'to approve', 'purchase', 'done']),
                            ('order_line.product_id', '=', comp.id)
                        ], limit=1)
                        if po:
                            today_str = str(self.env.cr.now().date())
                            if po.date_planned and str(po.date_planned)[:10] == today_str:
                                arriving_today = True
                                break
                    if arriving_today:
                        score += 50
                        reasonings.append("Missing materials are arriving today via PO.")
                        status = 'READY'
            else:
                score += 30
                reasonings.append("All materials are available.")

            # Check Workcenters
            if hasattr(mo, 'workorder_ids'):
                blocked = False
                for wo in mo.workorder_ids:
                    if hasattr(wo.workcenter_id, 'working_state') and wo.workcenter_id.working_state != 'normal':
                        blocked = True
                        
                if blocked:
                    status = 'BLOCKED'
                    score -= 40
                    reasonings.append("Required Work Center is blocked or under maintenance.")

            # Check Priority Flag
            if mo.priority == '1':
                score += 20
                reasonings.append("Marked as High Priority.")
                
            # Date deadlines
            if mo.date_start:
                start_date = mo.date_start.date()
                today = self.env.cr.now().date()
                if start_date < today:
                    score += 15
                    reasonings.append("MO is overdue.")
                elif start_date == today:
                    score += 10
                    reasonings.append("MO is scheduled for today.")

            # Cap score
            score = max(1, min(100, score))

            recommendations.append({
                'mo': mo,
                'score': score,
                'confidence': confidence,
                'status': status,
                'reasoning': " ".join(reasonings)
            })

        # Sort and Create Recommendations
        recommendations.sort(key=lambda x: (x['score'], x['mo'].id), reverse=True)
        
        rank = 1
        for rec in recommendations:
            self.env['ai.mo.priority.recommendation'].create({
                'analysis_id': analysis_record.id,
                'production_id': rec['mo'].id,
                'rank': rank,
                'priority_score': rec['score'],
                'confidence_score': rec['confidence'],
                'status': rec['status'],
                'reasoning': rec['reasoning']
            })
            rank += 1
            
        analysis_record.state = 'done'
