#!/usr/bin/env python3
"""Sync articles/*.md (Zenn-format masters) to Qiita via the Qiita API v2.

- New article (no item_id in sync/qiita.json): POST /api/v2/items, record the id.
- Existing article: PATCH /api/v2/items/<id>.
- Body conversion for Qiita: strip front matter, drop the cross-post note line,
  rewrite /images/... to raw.githubusercontent.com URLs.
Requires env QIITA_TOKEN.
"""
import json, os, re, sys, urllib.request, urllib.error

REPO = "Core-Nzj/blog"
RAW_BASE = f"https://raw.githubusercontent.com/{REPO}/main"
API = "https://qiita.com/api/v2"
TOKEN = os.environ.get("QIITA_TOKEN", "")
TOPIC_TAG_MAP = {"Muse": "Muse", "ai": "AI", "ffmpeg": "ffmpeg", "voisona": "VoiSona", "game": "game"}

def parse_front_matter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}, text
    fm_raw, body = m.group(1), text[m.end():]
    fm = {}
    for line in fm_raw.split("\n"):
        kv = re.match(r"^(\w+):\s*(.*)$", line)
        if not kv:
            continue
        key, val = kv.group(1), kv.group(2).strip()
        if val.startswith('"') and val.endswith('"'):
            fm[key] = val[1:-1]
        elif val.startswith("["):
            fm[key] = [x.strip().strip('"') for x in val.strip("[]").split(",") if x.strip()]
        elif val in ("true", "false"):
            fm[key] = val == "true"
        else:
            fm[key] = val
    return fm, body

def qiita_body(body):
    lines = body.split("\n")
    out = []
    for i, line in enumerate(lines):
        if i < 3 and "転載です" in line:
            continue
        out.append(line)
    text = "\n".join(out).lstrip("\n")
    return text.replace("(/images/", f"({RAW_BASE}/images/")

def api(method, path, payload=None):
    req = urllib.request.Request(API + path, method=method)
    req.add_header("Authorization", f"Bearer {TOKEN}")
    data = None
    if payload is not None:
        req.add_header("Content-Type", "application/json")
        data = json.dumps(payload).encode("utf-8")
    with urllib.request.urlopen(req, data=data, timeout=60) as res:
        return json.loads(res.read().decode("utf-8"))

def main():
    if not TOKEN:
        print("QIITA_TOKEN is not set", file=sys.stderr)
        return 1
    manifest_path = "sync/qiita.json"
    manifest = json.load(open(manifest_path, encoding="utf-8")) if os.path.exists(manifest_path) else {}
    changed = False
    failed = False
    for name in sorted(os.listdir("articles")):
        if not name.endswith(".md"):
            continue
        slug = name[:-3]
        text = open(f"articles/{name}", encoding="utf-8").read()
        fm, body = parse_front_matter(text)
        if fm.get("published") is not True:
            print(f"{slug}: skipped (not published)")
            continue
        entry = manifest.get(slug, {})
        tags = entry.get("tags")
        if not tags:
            tags = [TOPIC_TAG_MAP[t.lower()] for t in fm.get("topics", []) if t.lower() in TOPIC_TAG_MAP][:5]
        payload = {"title": fm.get("title", slug), "body": qiita_body(body),
                   "tags": [{"name": t} for t in tags], "private": False}
        try:
            if entry.get("item_id"):
                api("PATCH", f"/items/{entry['item_id']}", payload)
                print(f"{slug}: updated Qiita item {entry['item_id']}")
            else:
                res = api("POST", "/items", payload)
                manifest[slug] = {"item_id": res["id"], "tags": tags}
                changed = True
                print(f"{slug}: created Qiita item {res['id']} ({res['url']})")
        except urllib.error.HTTPError as e:
            failed = True
            print(f"{slug}: Qiita API error {e.code}: {e.read().decode('utf-8', 'replace')[:300]}", file=sys.stderr)
    if changed:
        os.makedirs("sync", exist_ok=True)
        json.dump(manifest, open(manifest_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("sync/qiita.json updated")
    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main())

# Trigger note: QIITA_TOKEN secret configured 2026-12-05; this push verifies the sync end to end.
