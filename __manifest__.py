# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Auto & S.I MRP Custom',
    'version': '1.0',
    'author': 'AUTONSI',
    'category': 'Stock',
    'maintainer': 'AUTONSI',
    'summary': """MRP Customization for Auto & S.I""",
    'website': 'https://www.autonsi.com/',
    'license': 'OPL-1',
    'support': 'info@craftsync.com',
    'depends': ['mrp'],
    'data': [
        # 'data/sequence.xml',
        'security/ir.model.access.csv',
        'views/mrp_production.xml',
        'views/mrp_workorder_views.xml',
    ],

    'assets': {
        'web.assets_backend': [
            # 'autonsi_sees_po/static/css/*.css',
        ],
        'web.assets_qweb': [
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'images': [],

}
