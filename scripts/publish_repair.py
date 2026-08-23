import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

START = "<!-- SIHM_REPAIR_START -->"
END = "<!-- SIHM_REPAIR_END -->"
OWNER_CREATOR = "Mewo喵呜"

body = os.environ.get("ISSUE_BODY", "")
if START not in body or END not in body:
    raise SystemExit("Missing SIHM repair markers")

block = body.split(START, 1)[1].split(END, 1)[0].strip()
block = re.sub(r"^\x60\x60\x60(?:json)?\s*", "", block, flags=re.I)
block = re.sub(r"\s*\x60\x60\x60$", "", block)
payload = json.loads(block)

creator = str(payload.get("creator", "")).strip()
card = str(payload.get("card", "")).strip()
if creator != OWNER_CREATOR:
    raise SystemExit("Only Mewo喵呜 repair packages are accepted")
if not card or len(card) > 120:
    raise SystemExit("Invalid card name")

mappings = []
seen = set()
for row in payload.get("mappings", []):
    old = str(row.get("from", "")).strip()
    new = str(row.get("to", "")).strip()
    if not old or not re.match(r"^https?://", new, re.I):
        raise SystemExit("Every mapping needs a source and a complete HTTP(S) target")
    key = (old, new)
    if key not in seen:
        seen.add(key)
        mappings.append({"from": old, "to": new})

if not mappings or len(mappings) > 500:
    raise SystemExit("Repair package must contain 1-500 mappings")

path = Path("repairs.json")
registry = json.loads(path.read_text(encoding="utf-8"))
repairs = registry.setdefault("repairs", [])
repair_id = hashlib.sha256(f"{creator}\n{card}".encode()).hexdigest()[:16]
entry = {
    "id": repair_id,
    "creator": creator,
    "card": card,
    "message": f"{creator}已经帮你修正了{creator}卡的所有图床，是否需要一键同步？",
    "updated_at": datetime.now(timezone.utc).isoformat(),
    "mappings": mappings,
}
repairs[:] = [x for x in repairs if not (x.get("creator") == creator and x.get("card") == card)]
repairs.append(entry)
repairs.sort(key=lambda x: (x.get("creator", ""), x.get("card", "")))
path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
