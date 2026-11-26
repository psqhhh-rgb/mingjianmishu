import os, sys, json, subprocess, base64, urllib.request, urllib.error
sys.stdout.reconfigure(encoding="utf-8")

TOKEN = os.environ["TOK"]
REPO = "psqhhh-rgb/mingjianmishu"
API = "https://api.github.com"
ROOT = os.getcwd()


def sh(*args, binary=False):
    r = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=ROOT, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "ignore"))
    return r.stdout if binary else r.stdout.decode("utf-8")


def api(method, path, data=None, timeout=180, retries=6):
    body = json.dumps(data).encode() if data is not None else None
    for i in range(retries):
        try:
            req = urllib.request.Request(API + path, data=body, method=method)
            req.add_header("Authorization", "Bearer " + TOKEN)
            req.add_header("Accept", "application/vnd.github+json")
            req.add_header("X-GitHub-Api-Version", "2022-11-28")
            req.add_header("User-Agent", "diag")
            if body:
                req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read().decode()
                return json.loads(raw) if raw else {}
        except Exception as e:
            if i == retries - 1:
                raise
            print(f"  [重试 {type(e).__name__}] {i+1}", flush=True)
            import time as _t; _t.sleep(3 + i * 3)


def local_blobs():
    d = {}
    for line in sh("ls-tree", "-r", "HEAD").splitlines():
        if not line.strip():
            continue
        meta, path = line.split("\t", 1)
        mode, typ, sha = meta.split()
        if typ == "blob":
            d[path] = sha
    return d


def remote_blobs(tree_sha):
    d = {}
    for ent in api("GET", f"/repos/{REPO}/git/trees/{tree_sha}?recursive=1").get("tree", []):
        if ent["type"] == "blob":
            d[ent["path"]] = ent["sha"]
    return d


base = api("GET", f"/repos/{REPO}/git/ref/heads/main")["object"]["sha"]
base_tree = api("GET", f"/repos/{REPO}/git/commits/{base}")["tree"]["sha"]
local = local_blobs()
remote = remote_blobs(base_tree)
to_up = [p for p, sha in local.items() if remote.get(p) != sha]
print("base", base[:8], "待上传", len(to_up))
for i, p in enumerate(to_up):
    size = len(sh("cat-file", "blob", f"HEAD:{p}", binary=True))
    print(f"{i:3d} {size:9d} {p}")
