# -*- coding: utf-8 -*-
# Part of Aktiv software.
# See LICENSE file for full copyright and licensing details.

{
    "name": "AK UI Translation",
    "version": "19.0.1.0.0",
    "summary": "Extend code translations to include XML and JS (PO-based)",
    "description": """
        This module extends transifex.code.translation to:
        - Load Python translations (default)
        - Load XML and JS translations from PO files
        - Provide unified translation view
    """,
    "author": "Aktiv Softwere",
    "company": "Aktiv software",
    "website": "https://www.aktivsoftware.com/",
    "license": "LGPL-3",
    "category": "Tools",
    "depends": [
        "transifex",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/transifex_code_translation_view.xml",
        "wizard/translation_auto_sync_view.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "ak_auto_translation_edit/static/src/js/translation_dialog_patch.js",
            "ak_auto_translation_edit/static/src/xml/translation_dialog_patch.xml",
        ],
    },
    "installable": True,
    "application": True,
    "auto_install": False,
}
