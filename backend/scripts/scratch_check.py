import sys
sys.path.insert(0, '.')
from dotenv import load_dotenv
load_dotenv('.env')
from app.core.supabase import get_supabase_client

db = get_supabase_client()

# Check recent complaints and their embeddings
res = db.table('complaints').select('id,status,embedding,department,created_at').order('created_at', desc=True).limit(10).execute()
print("=== Recent complaints (embedding check) ===")
for r in res.data:
    emb = r.get('embedding')
    emb_info = f"[dim={len(emb)}]" if emb else "NULL"
    print(f"id={r['id'][:8]}  status={r['status']}  dept={r['department']}  embedding={emb_info}")

# Check incident counts
res2 = db.table('incidents').select('id,title,complaint_count,department').order('created_at', desc=True).limit(15).execute()
print("\n=== Recent incidents ===")
for r in res2.data:
    print(f"id={r['id'][:8]}  count={r['complaint_count']}  dept={r['department']}  title={r['title'][:45]}")
