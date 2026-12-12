import sys
sys.path.insert(0, '.')
from dotenv import load_dotenv
load_dotenv('.env')
from app.core.supabase import get_supabase_client

db = get_supabase_client()
res = db.table('complaints').select('id, complaint_text, department, category, incident_id, created_at').execute()
print(f"Total complaints in DB: {len(res.data)}")
for c in res.data:
    inc = str(c.get('incident_id'))[:8] if c.get('incident_id') else 'None'
    txt = c.get('complaint_text', '')[:50].replace('\n', ' ')
    print(f"{c['id'][:8]} | dept={c.get('department')} | inc={inc} | {txt}")
