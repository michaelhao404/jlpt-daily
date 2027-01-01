"""第一次設定：建立公開的 GitHub repository、推送、開啟 GitHub Pages。可以重複執行。"""
import json, shutil, subprocess, sys
from common import *
NAME = "jlpt-daily"

def run(*a, ok=False, data=None):
    r = subprocess.run(a, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", input=data)
    if r.returncode and not ok: print("✗ " + " ".join(a) + "\n" + (r.stderr or r.stdout).strip()); raise SystemExit(1)
    return r

for tool, label in (("git", "Git"), ("gh", "GitHub CLI")):
    if not shutil.which(tool): print(f"✗ 找不到 {label}，請先安裝"); raise SystemExit(1)
if run("gh", "auth", "status", ok=True).returncode: print("✗ 尚未登入 GitHub，請先執行 gh auth login"); raise SystemExit(1)
run("gh", "auth", "setup-git")
me = json.loads(run("gh", "api", "user").stdout); user = me["login"]; repo = f"{user}/{NAME}"

if run(sys.executable, "tools/publish.py", "--no-push", ok=True).returncode: print("✗ 課程檢查沒過，請先執行 python tools/publish.py --no-push 查看"); raise SystemExit(1)
if not (ROOT / ".git").exists(): run("git", "init"); run("git", "symbolic-ref", "HEAD", "refs/heads/main")
if not run("git", "config", "user.email", ok=True).stdout.strip():
    run("git", "config", "user.name", user); run("git", "config", "user.email", f"{me['id']}+{user}@users.noreply.github.com")
run("git", "add", "-A")
if run("git", "diff", "--cached", "--quiet", ok=True).returncode: run("git", "commit", "-m", "init")

if not run("git", "remote", ok=True).stdout.strip():
    if run("gh", "api", f"repos/{repo}", ok=True).returncode == 0:
        print(f"✗ GitHub 上已經有 {repo}，為了不蓋掉它先停下來。若那就是這個專案，執行：git remote add origin https://github.com/{repo}.git，再重跑一次"); raise SystemExit(1)
    run("gh", "repo", "create", repo, "--public"); run("git", "remote", "add", "origin", f"https://github.com/{repo}.git")
run("git", "push", "-u", "origin", "HEAD:main")
remote = run("git", "remote", "get-url", "origin").stdout.strip().removesuffix(".git").replace(":", "/").split("/")
repo = "/".join(remote[-2:])
if run("gh", "api", f"repos/{repo}/pages", ok=True).returncode:
    run("gh", "api", "--method", "POST", f"repos/{repo}/pages", "--input", "-", data=json.dumps({"source": {"branch": "main", "path": "/docs"}}))
url = json.loads(run("gh", "api", f"repos/{repo}/pages").stdout)["html_url"]
print(f"✓ 完成。約 1～2 分鐘後可以打開：{url}")
