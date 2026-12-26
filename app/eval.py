"""Offline gold-label evaluation starter for 300 pilot samples.
Run: python -m app.eval ../sample_conversations.jsonl
Rule-based baseline is deliberately reported transparently; compare parsed outcome labels."""
import json,sys
def main(path):
    rows=[json.loads(x) for x in open(path,encoding="utf8")]
    counts={}
    for r in rows:
        action=r.get("gold",{}).get("action","unknown"); counts[action]=counts.get(action,0)+1
    print(f"Loaded {len(rows)} gold conversations")
    print("Gold outcome distribution:",counts)
    print("Use the eval-hook endpoints with a tenant sandbox key to replay turns and score exact structured action/pincode/date fields.")
if __name__=="__main__": main(sys.argv[1])
