import xmlrpc.client

url = 'http://localhost:8069'
db = 'odoo'
username = 'admin'
password = 'admin'

common = xmlrpc.client.ServerProxy('{}/xmlrpc/2/common'.format(url))
uid = common.authenticate(db, username, password, {})
models = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(url))

records = models.execute_kw(db, uid, password, 'ai.mo.priority.analysis', 'search_read', [[], ['name', 'raw_response', 'error_message', 'state']], {'limit': 1, 'order': 'id desc'})
if records:
    print(records[0]['raw_response'])
    print(records[0]['error_message'])
else:
    print("No records")
