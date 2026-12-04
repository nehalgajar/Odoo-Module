import xmlrpc.client

url = "http://localhost:8088"
db = "odoo"
username = "admin"
password = "admin"

common = xmlrpc.client.ServerProxy('{}/xmlrpc/2/common'.format(url))
try:
    uid = common.authenticate(db, username, password, {})
    models = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(url))

    analysis = models.execute_kw(db, uid, password, 'ai.mo.priority.analysis', 'search_read', [[]], {'limit': 1, 'order': 'id desc'})
    if analysis:
        print(f"Latest Analysis ID: {analysis[0]['id']}")
        actions = models.execute_kw(db, uid, password, 'ai.mo.priority.action', 'search_read', [[('analysis_id', '=', analysis[0]['id'])]])
        print(f"Found {len(actions)} actions for this analysis.")
        for act in actions:
            print(f" - {act.get('action_type', '')}: {act.get('description', '')}")
    else:
        print("No analysis found.")
except Exception as e:
    print(f"Error: {e}")
