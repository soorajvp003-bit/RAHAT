import sys
sys.path.insert(0, '.')
from dotenv import load_dotenv
load_dotenv('.env')
from app.core.supabase import get_supabase_client

db = get_supabase_client()

# Clean up all complaints and incidents to start completely fresh for Phase 5
print("Cleaning up database complaints and incidents...")

# Get all complaints
c_res = db.table('complaints').select('id').execute()
c_ids = [r['id'] for r in (c_res.data or [])]
if c_ids:
    batch_size = 50
    for i in range(0, len(c_ids), batch_size):
        batch = c_ids[i:i + batch_size]
        db.table('complaints').delete().in_('id', batch).execute()
    print(f"Deleted {len(c_ids)} complaints.")

# Get all incidents
inc_res = db.table('incidents').select('id').execute()
inc_ids = [r['id'] for r in (inc_res.data or [])]
if inc_ids:
    for i in range(0, len(inc_ids), batch_size):
        batch = inc_ids[i:i + batch_size]
        db.table('incidents').delete().in_('id', batch).execute()
    print(f"Deleted {len(inc_ids)} incidents.")

print("Database cleaned and ready for Phase 5 demo seed.")
