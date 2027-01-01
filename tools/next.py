"""告訴 AI 下一課要寫什麼。印出 DONE 代表沒有工作。加 --until 46 可以一次先寫到第 46 天。"""
import datetime as dt, json, sys
from common import *
cfgp = ROOT / "config.json"; cfg = json.loads(cfgp.read_text(encoding="utf-8"))
today = dt.date.today()
if not cfg["start"]:
    cfg["start"] = today.isoformat()
    cfgp.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
days, have = plan(), existing()
target = min((today - dt.date.fromisoformat(cfg["start"])).days + 1 + cfg["buffer"], len(days))
if "--until" in sys.argv:
    u = sys.argv[sys.argv.index("--until") + 1].upper()
    target = max(d["day"] for d in days if d["level"] == u) if u in LEVELS else min(int(u), len(days))   # 一次先寫到第幾天
n = next((d for d in range(1, target + 1) if d not in have), None)
if n is None:
    print("DONE：課程進度已足夠，不用再產生新課。"); raise SystemExit
p = days[n - 1]; lv = p["level"]
if "--brief" in sys.argv:   # 要求存到 brief.txt，畫面只印一行
    print(f"下一課：第 {n}／{target} 天，檔案 lessons/day-{n:03d}.json，要求已存到 brief.txt")
    sys.stdout = open(ROOT / "brief.txt", "w", encoding="utf-8")
print(f"要寫的檔案：lessons/day-{n:03d}.json\n天數：{n}/{len(days)}　級數：{lv}　type：{p['type']}")
prev = {d: load(d) for d in have if d < n}
if p["type"] == "lesson":
    print("主題：" + p["theme"])
    print("grammar（name 必須一字不差，依此順序）：" + json.dumps(p["grammar"], ensure_ascii=False))
    print(f"新單字數：剛好 {VOCAB[lv]} 個，符合 {lv} 程度與主題")
    print("測驗題數：" + json.dumps(QUIZ, ensure_ascii=False))
    print("間隔複習，請把下列舊單字自然用進例句、閱讀或選項（至少 4 個）：")
    for gap in (1, 3, 7, 14, 30):
        if n - gap in prev and prev[n - gap]["vocab"]:
            print(f"  第{n-gap}天：" + "、".join(v["w"] for v in prev[n - gap]["vocab"][:6]))
elif p["type"] == "pack":
    print("單字包：" + p["theme"])
    print(f"單字剛好 {PACK_VOCAB} 個；grammar 給空陣列，不要 reading")
    print("測驗題數：" + json.dumps(QUIZ_PACK, ensure_ascii=False))
else:
    print("複習日：vocab 給空陣列；grammar 寫 2～4 則「易混淆文法比較」，name 自訂。測驗只考下面範圍。")
    print("測驗題數：" + json.dumps(QUIZ_REVIEW, ensure_ascii=False))
    for d in range(max([0] + [x["day"] for x in days[:n - 1] if x["type"] == "review"]) + 1, n):
        if d in prev:
            print(f"  第{d}天 文法：" + "、".join(g["name"] for g in prev[d]["grammar"]))
            print("        單字：" + "、".join(f"{v['w']}（{v['r']}）" for v in prev[d]["vocab"]))
lo, hi = READ_LEN[lv]
if p["type"] != "pack": print(f"閱讀長度：{lo}～{hi} 個日文字（不含假名標注）")
print("已教過、不可再列為新單字：" + "、".join(v["w"] for d in prev for v in prev[d]["vocab"]))
