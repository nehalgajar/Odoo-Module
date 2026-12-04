{
    "name": "Production Priority Decision Agent",
    "version": "1.0",
    "category": "Extra Tools",
    "summary": "AI-powered Production Priority Decision Agent for Odoo Manufacturing.",
    "description": """
        This application helps Production Managers decide which
        Manufacturing Order (MO) should be executed first.
        It analyzes all open MOs and recommends execution
        priority with detailed reasoning.
    """,
    "author": "Odoo Expert",
    "depends": [
        "mrp", "stock", "sale_management", "purchase"
    ],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/menus.xml",
        "wizards/analyze_mo_wizard_views.xml",
        "views/dashboard_views.xml",
        "views/ai_mo_priority_analysis_views.xml",
        "views/ai_mo_priority_recommendation_views.xml",
        "views/mrp_production_views.xml",
        "views/res_config_settings_views.xml",
        "data/demo_data.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "production_priority_decision_agent/static/src/xml/dashboard.xml",
            "production_priority_decision_agent/static/src/js/dashboard.js",
        ],
    },
    "installable": True,
    "application": True,
    "license": "LGPL-3",
}
