"""用 Microsoft 的日文神經語音產生 mp3（套件 edge-tts，需要網路，不需帳號）。已有的檔案不會重做。"""
import asyncio, hashlib
from common import *
VOICE = {"f": "ja-JP-NanamiNeural", "m": "ja-JP-KeitaNeural"}

def name(k, text): return hashlib.sha1((VOICE[k] + "|" + text).encode()).hexdigest()[:12]
def clips(L):
    """這一課所有要唸的句子：(聲音, 文字, 檔名)"""
    out = [("f", v.get("say", v["w"])) for v in L["vocab"]] + [("f", v["ex"]) for v in L["vocab"]]
    out += [("f", e["ja"]) for g in L["grammar"] for e in g["examples"]] + [("f", t) for t in L.get("reading", {}).get("text", [])]
    out += [("m" if a["s"] == "男" else "f", a["t"]) for q in L["quiz"] for a in q.get("audio") or []]
    return [(k, plain(t), name(k, plain(t))) for k, t in out]

async def _run(jobs, folder):
    import edge_tts
    sem, failed = asyncio.Semaphore(4), 0
    async def one(k, text, h):
        nonlocal failed
        tmp, dst = folder / f"{h}.part", folder / f"{h}.mp3"
        async with sem:
            for i in range(3):
                try:
                    await asyncio.wait_for(edge_tts.Communicate(text, VOICE[k]).save(str(tmp)), 60)
                    if tmp.stat().st_size > 500: tmp.replace(dst); return
                except Exception: await asyncio.sleep(2 * (i + 1))
            tmp.unlink(missing_ok=True); failed += 1
    await asyncio.gather(*(one(*j) for j in jobs))
    return failed

def build(lessons, folder):
    folder.mkdir(parents=True, exist_ok=True)
    want = {h: (k, t, h) for L in lessons for k, t, h in clips(L)}
    for f in folder.glob("*"):
        if f.stem not in want or f.suffix != ".mp3": f.unlink()
    jobs = [j for h, j in want.items() if not (folder / f"{h}.mp3").exists()]
    if not jobs: return 0
    try: import edge_tts
    except ImportError: print("! 尚未安裝語音套件，請先執行：python -m pip install edge-tts"); return len(jobs)
    print(f"正在產生 {len(jobs)} 個日文音檔…")
    return asyncio.run(_run(jobs, folder))
