env = self.env
mos = env['mrp.production'].search([('name', '=', 'WH/MO/00029')])
for mo in mos:
    print(mo.name)
    for move in mo.move_raw_ids:
        virtual = move.product_id.virtual_available if hasattr(move.product_id, 'virtual_available') else 0
        print(f"  {move.product_id.name}: req={move.product_uom_qty}, state={move.state}, virtual={virtual}")
