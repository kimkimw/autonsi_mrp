from odoo import fields, models, api


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    @api.depends('bom_id', 'product_id', 'product_qty', 'product_uom_id')
    def _compute_workorder_ids(self):
        for production in self:
            production.workorder_ids = [(5, 0, 0)]

    @api.model
    def _distribute_qty_remaining(self):
        for production in self:
            if production.product_qty > 0 and production.workorder_ids:
                total_qty = int(production.product_qty)
                workorders = production.workorder_ids
                count = len(workorders)

                # Chia lấy phần nguyên và phần dư
                base_qty = total_qty // count
                remainder = total_qty % count

                # Gán số lượng
                for index, wo in enumerate(workorders):
                    qty = base_qty + (1 if index < remainder else 0)
                    wo.qty_remaining = qty
                    wo.qty_production = qty

    @api.onchange('workorder_ids')
    def _onchange_workorder_ids(self):
        self._distribute_qty_remaining()

    def action_confirm(self):
        res = super().action_confirm()
        self._distribute_qty_remaining()
        return res

    def write(self, vals):
        res = super().write(vals)
        if 'workorder_ids' in vals:
            self._distribute_qty_remaining()
        return res


class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'
