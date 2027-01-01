"""一次寫完一整個級數：python tools/batch.py N4
每一課都開新的 Claude Code 對話，品質不會隨課數下降。中斷後重跑會從還沒寫的那課接下去。"""
import argparse, json, os, shutil, subprocess, sys, time
from common import *
ap = argparse.ArgumentParser(); ap.add_argument("level", choices=LEVELS); ap.add_argument("--model", default="opus")
ap.add_argument("--no-push", action="store_true"); a = ap.parse_args()
claude = shutil.which("claude")
if not claude: print("✗ 找不到 claude 指令，請先安裝 Claude Code"); raise SystemExit(1)
days = plan(); last = max(d["day"] for d in days if d["level"] == a.level)
env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}   # 用訂閱帳號，不走 API 計費
env["PYTHONIOENCODING"] = "utf-8"

def tool(*args):
    r = subprocess.run([sys.executable, *args], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()

def ask(prompt):
    """開一個新對話。碰到用量上限就等 20 分鐘再試，最多等 8 小時。"""
    for _ in range(24):
        r = subprocess.run([claude, "-p", "--model", a.model, "--output-format", "json", "--permission-mode", "acceptEdits",
                            "--tools", "Read,Write,Edit", "--strict-mcp-config"], input=prompt, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        try: out = json.loads(r.stdout); bad, msg = out.get("is_error"), str(out.get("result"))
        except ValueError: bad, msg = True, (r.stdout + r.stderr).strip()
        if not bad and not r.returncode: return
        if "limit" not in msg.lower(): print("✗ Claude Code 執行失敗：" + msg[:500]); raise SystemExit(1)
        print("  用量到上限，20 分鐘後自動重試：" + msg[:120], flush=True); time.sleep(1200)
    print("✗ 等太久了，之後再執行一次就會接著寫"); raise SystemExit(1)

def publish():
    if a.no_push: return
    code, out = tool("tools/publish.py"); print("  " + out.splitlines()[-1], flush=True)

RULE = "依照 AGENTS.md 的內容規則與測驗規則。你只負責寫 lessons 裡的這一個檔案，next.py 與 publish.py 由外部程式執行，你不用執行。"
fresh = 0
while True:
    code, brief = tool("tools/next.py", "--until", str(last))
    if code: print(brief); raise SystemExit(1)
    if brief.startswith("DONE"): break
    n = int(re.search(r"day-(\d+)\.json", brief).group(1)); t = time.time()
    print(f"[{n}/{last}] 撰寫中…", flush=True)
    ask(f"{RULE}\n先讀 lessons/day-001.json 當範本，再寫這一課：\n\n{brief}\n\n寫完後遮住答案，把每一題重做一遍，並確認每個假名標注，有錯就改。")
    for attempt in range(4):
        code, out = tool("tools/publish.py", "--no-push") if path(n).exists() else (1, f"檔案 lessons/day-{n:03d}.json 沒有寫出來")
        if not code: break
        if attempt == 3: print(out + f"\n✗ 第 {n} 天修了三次仍沒通過，先停在這裡"); raise SystemExit(1)
        print("  檢查沒過，請 Claude 修正…", flush=True)
        ask(f"{RULE}\n修正 lessons/day-{n:03d}.json，以下是檢查結果（只改有問題的地方）：\n{out}\n\n這一課的要求：\n{brief}")
    print(f"  ✓ 完成（{(time.time() - t) / 60:.0f} 分鐘）", flush=True); fresh += 1
    if fresh % 5 == 0: publish()
publish(); print(f"✓ {a.level} 全部完成，共到第 {last} 天")
