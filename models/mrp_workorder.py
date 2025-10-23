from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_round


class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'

    lot_id = fields.Many2one('stock.lot', string='Produced Lot', copy=False)

    qty_remaining = fields.Float(
        string='Quantity Remaining',
        digits='Product Unit of Measure',
        store=True,
        compute=False,  # tắt compute mặc định
    )

    @api.onchange('workcenter_id')
    def onchange_name(self):
        self.name = self.workcenter_id.name

    @api.depends('production_availability', 'blocked_by_workorder_ids.state')
    def _compute_state(self):
        for workorder in self:
            # Nếu đã done hoặc cancel thì giữ nguyên, không tính lại
            if workorder.state in ('done', 'cancel', 'progress'):
                continue

            # Nếu production bị hủy thì workorder cũng cancel
            if workorder.production_id.state == 'cancel':
                workorder.state = 'cancel'
                continue

            # Nếu đã sản xuất xong thì done
            if workorder.qty_produced >= workorder.qty_production:
                workorder.state = 'done'
                continue

            # Nếu nguyên vật liệu đã được gán -> cho phép tất cả ready luôn
            if workorder.production_availability == 'assigned':
                workorder.state = 'ready'
                continue

            # Nếu chưa đủ vật tư thì vẫn waiting/pending như cũ
            if self._context.get('no_recursion'):
                continue

            workorder.state = 'waiting'

    @api.depends('qty_production', 'qty_reported_from_previous_wo', 'qty_produced')
    def _compute_default_qty_remaining(self):
        """Hàm compute qty_remaining mặc định"""
        for wo in self:
            if wo.production_id.product_uom_id:
                wo.qty_remaining = max(
                    float_round(wo.qty_production - wo.qty_reported_from_previous_wo - wo.qty_produced,
                                precision_rounding=wo.production_id.product_uom_id.rounding), 0)
            else:
                wo.qty_remaining = 0

    def _create_lot_for_workorder(self):
        for wo in self:
            if wo.lot_id:
                continue
            product = wo.production_id.product_id
            if not product:
                raise UserError(_('Workorder %s has no product configured') % wo.name)

            lot_name = f"{wo.production_id.name or 'MO'}-{wo.name}"
            existing = self.env['stock.lot'].search(
                [('name', '=like', lot_name + '%'), ('product_id', '=', product.id)])
            seq = len(existing) + 1
            lot_name = f"{lot_name}-{seq}"

            lot = self.env['stock.lot'].create({
                'name': lot_name,
                'product_id': product.id,
                'company_id': wo.company_id.id,
            })
            wo.lot_id = lot

            mrp_lot = self.env['mrp.production'].create({
                'product_id': product.id,
                'product_qty': wo.qty_remaining,
                'product_uom_id': product.uom_id.id,
                'bom_id': wo.production_bom_id.id,
                'company_id': self.env.user.company_id.id,
            })
            mrp_lot._onchange_product_id()
            mrp_lot.action_confirm()
            mrp_lot.lot_producing_id = lot.id
        return True

    # def button_start(self):
    #     res = super(MrpWorkorder, self).button_start()
    #     self._create_lot_for_workorder()
    #     return res

    def button_finish(self):
        self._create_lot_for_workorder()
        res = super(MrpWorkorder, self).button_finish()

        for wo in self:
            lot = wo.lot_id
            if not lot:
                continue

            qty = 0.0
            if hasattr(wo, 'qty_done') and wo.qty_done is not None:
                qty = float(wo.qty_done)
            elif hasattr(wo, 'qty_produced') and wo.qty_produced is not None:
                qty = float(wo.qty_produced)

            moves = wo.production_id.move_finished_ids.filtered(lambda m: m.product_id == wo.production_id.product_id)

            for move in moves:
                if move.move_line_ids:
                    remaining = qty
                    for mline in move.move_line_ids:
                        if remaining <= 0:
                            break
                        mline.write({'lot_id': lot.id})
                        if hasattr(mline, 'qty_done') and mline.qty_done:
                            remaining -= float(mline.qty_done)
                        else:
                            remaining = 0
                else:
                    vals = {
                        'move_id': move.id,
                        'product_id': move.product_id.id,
                        'product_uom_id': move.product_uom.id,
                        'lot_id': lot.id,
                        'qty_done': qty or move.product_uom_qty,
                        'company_id': move.company_id.id,
                        'location_id': move.location_id.id,
                        'location_dest_id': move.location_dest_id.id,
                    }
                    self.env['stock.move.line'].create(vals)
        return res
