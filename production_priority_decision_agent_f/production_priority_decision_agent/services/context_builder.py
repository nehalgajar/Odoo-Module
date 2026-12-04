import json

class ContextBuilder:
    def __init__(self, env):
        self.env = env

    def build_context(self):
        domain = [('state', '=', 'confirmed')]
        mos = self.env['mrp.production'].search(domain)
        
        mo_data = []
        for mo in mos:
            components = []
            for move in mo.move_raw_ids:
                components.append({
                    'product': move.product_id.display_name,
                    'required_qty': move.product_uom_qty,
                    'stock_state': move.state, # 'assigned' = available, 'confirmed' = unreserved
                    'forecasted_qty': move.product_id.virtual_available if hasattr(move.product_id, 'virtual_available') else 0
                })
                
            workcenters_needed = []
            if hasattr(mo, 'workorder_ids'):
                for wo in mo.workorder_ids:
                    workcenters_needed.append({
                        'workcenter': wo.workcenter_id.name,
                        'workorder_state': wo.state,
                        'workcenter_state': wo.workcenter_id.working_state if hasattr(wo.workcenter_id, 'working_state') else 'normal',
                        'duration_expected': wo.duration_expected
                    })
                    
            mo_data.append({
                'id': mo.id,
                'name': mo.name,
                'product': mo.product_id.name,
                'qty': mo.product_qty,
                'state': mo.state,
                'priority': mo.priority,
                'date_start': str(mo.date_start) if mo.date_start else None,
                'date_finished': str(mo.date_finished) if mo.date_finished else None,
                'reservation_state': mo.reservation_state,
                'components': components,
                'workcenters_needed': workcenters_needed
            })
            
        # Safely fetch data from various Odoo modules if installed
        def safe_search(model_name, domain, fields_to_read, limit=50):
            try:
                if model_name in self.env:
                    records = self.env[model_name].search(domain, limit=limit)
                    return records.read(fields_to_read)
            except Exception:
                pass
            return []

        purchases = safe_search('purchase.order', [('state', 'in', ['draft', 'sent', 'to approve', 'purchase'])], ['name', 'state', 'partner_id', 'date_planned'])
        sales = safe_search('sale.order', [('state', 'in', ['sale', 'done'])], ['name', 'state', 'partner_id', 'date_order', 'commitment_date'])
        inventory = safe_search('stock.quant', [('quantity', '>', 0)], ['product_id', 'location_id', 'quantity', 'reserved_quantity'], limit=100)
        workcenters = safe_search('mrp.workcenter', [], ['name', 'working_state', 'capacity'])
        maintenance = safe_search('maintenance.request', [('stage_id.done', '=', False)], ['name', 'equipment_id', 'schedule_date'])
        employees = safe_search('hr.employee', [], ['name', 'job_title'])
        quality = safe_search('quality.alert', [('stage_id.done', '=', False)], ['name', 'product_id', 'reason_id'])
        eco = safe_search('mrp.eco', [('state', 'in', ['progress', 'rebase'])], ['name', 'product_tmpl_id', 'state'])

        context = {
            'manufacturing_orders': mo_data,
            'purchase_orders': purchases,
            'sale_orders': sales,
            'inventory_overview': inventory,
            'workcenters': workcenters,
            'maintenance_requests': maintenance,
            'employees_available': employees,
            'quality_alerts': quality,
            'engineering_changes': eco,
            'system_date': str(self.env.cr.now())
        }
        return json.dumps(context, default=str, indent=2)
