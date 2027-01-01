import json, math, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
LESSONS, DOCS = ROOT / "lessons", ROOT / "docs"
LEVELS = ["N4", "N3", "N2", "N1"]
PER_LESSON = {"N4": 2, "N3": 1, "N2": 1, "N1": 1}     # 每課新文法數
VOCAB = {"N4": 12, "N3": 15, "N2": 15, "N1": 15}      # 每課新單字數
READ_LEN = {"N4": (150, 280), "N3": (230, 420), "N2": (350, 620), "N1": (500, 950)}
PACK_VOCAB = 15                                        # 單字包的單字數
# 題型順序就是網頁上的出題順序
TYPES = ["讀音", "漢字", "語彙", "近義", "用法", "文法", "排序", "克漏字", "讀解", "情報檢索", "聽解", "即時應答"]
QUIZ = {"讀音": 2, "漢字": 2, "語彙": 3, "近義": 1, "用法": 1, "文法": 3, "排序": 1, "讀解": 2, "聽解": 2, "即時應答": 1}
QUIZ_REVIEW = {"讀音": 4, "漢字": 4, "語彙": 5, "文法": 6, "排序": 2, "克漏字": 3, "讀解": 2, "情報檢索": 2, "聽解": 2}
QUIZ_PACK = {"讀音": 2, "漢字": 2, "語彙": 3, "近義": 2, "用法": 1}
for s in (sys.stdout, sys.stderr):
    try: s.reconfigure(encoding="utf-8")   # Windows 主控台預設不是 UTF-8
    except Exception: pass

def syllabus():
    out, cur = {}, None
    for line in (ROOT / "syllabus.txt").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line: continue
        if line.startswith("["): cur = line[1:-1]; out[cur] = []
        else: out[cur] += [x.strip() for x in line.split("|") if x.strip()]
    return out

def plan():
    """整份課程表。
    N4：每 2 課插 1 個單字包，每 6 課（加 3 個單字包）之後一次總複習。
    N3 以上：每級內第 7、14、21… 天是複習日。"""
    syl, days = syllabus(), []
    def add(lv, type, theme, grammar=()): days.append(dict(day=len(days) + 1, level=lv, type=type, grammar=list(grammar), theme=theme))
    for lv in LEVELS:
        g, k = syl[lv], PER_LESSON[lv]
        chunks = [g[i:i + k] for i in range(0, len(g), k)]
        themes = syl.get("themes_" + lv) or syl["themes"]
        lessons = 0
        def lesson():
            nonlocal lessons
            add(lv, "lesson", themes[lessons % len(themes)], chunks.pop(0)); lessons += 1
        if lv == "N4":
            packs = iter(syl["packs_N4"])
            while chunks:
                for i in range(1, 7):
                    if not chunks: break
                    lesson()
                    if i % 2 == 0: add(lv, "pack", next(packs))
                add(lv, "review", "總複習" if chunks else "N4 總複習")
        else:
            n = 0
            while chunks:
                n += 1
                if n % 7 == 0: add(lv, "review", "本週總複習")
                else: lesson()
            add(lv, "review", lv + " 總複習")   # 級別結業總複習
    return days

def path(n): return LESSONS / f"day-{n:03d}.json"
def load(n): return json.loads(path(n).read_text(encoding="utf-8"))
def existing(): return sorted(int(p.stem[4:]) for p in LESSONS.glob("day-*.json") if p.stem[4:].isdigit())
RUBY = re.compile(r"\{([^{}|]+)\|([^{}|]+)\}")
def plain(s): return RUBY.sub(r"\1", s).replace("[[", "").replace("]]", "")

# ---- 活用變化由程式計算，不交給 AI 寫，避免寫錯 ----
ROWS = {"う": "わいうえお", "く": "かきくけこ", "ぐ": "がぎぐげご", "す": "さしすせそ", "つ": "たちつてと",
        "ぬ": "なにぬねの", "ぶ": "ばびぶべぼ", "む": "まみむめも", "る": "らりるれろ"}
TE = {"う": "って", "つ": "って", "る": "って", "む": "んで", "ぶ": "んで", "ぬ": "んで", "く": "いて", "ぐ": "いで", "す": "して"}
CONJ = ["一類", "二類", "する", "来る", "い", "な"]

def conjugate(v):
    """回傳 [標籤, 漢字寫法, 讀音]；前四個是最常用的。"""
    w, r, c = v["w"], v["r"], v.get("conj")
    if not c: return []
    def mk(cut, pairs, cw=None): return [[k, w[:len(w) - cut] + x, r[:len(r) - cut] + x] for k, x in pairs]
    if c == "い":
        if r.endswith("いい") and w.endswith(("いい", "良い")) and not w.endswith("かわいい"): w, r = w[:-2] + "よい", r[:-2] + "よい"
        return mk(1, [("否定", "くない"), ("過去", "かった"), ("て形", "くて"), ("副詞", "く"), ("假定", "ければ"), ("名詞化", "さ")])
    if c == "な":
        return mk(0, [("接名詞", "な"), ("副詞", "に"), ("否定", "じゃない"), ("過去", "だった"), ("中止", "で"), ("假定", "なら")])
    if c == "二類":
        b = [("ます形", "ます"), ("て形", "て"), ("た形", "た"), ("ない形", "ない")]
        x = [("可能", "られる"), ("被動", "られる"), ("使役", "させる"), ("意向", "よう"), ("命令", "ろ")]
        cut, ba, ta = 1, "れば", "たら"
    elif c == "する":
        b = [("ます形", "します"), ("て形", "して"), ("た形", "した"), ("ない形", "しない")]
        x = [("可能", "できる"), ("被動", "される"), ("使役", "させる"), ("意向", "しよう"), ("命令", "しろ")]
        cut, ba, ta = (2 if w.endswith("する") else 0), "すれば", "したら"
    elif c == "来る":
        W, Q = w[:-1], r[:-2]
        f = [("ます形", "き", "ます"), ("て形", "き", "て"), ("た形", "き", "た"), ("ない形", "こ", "ない"), ("可能", "こ", "られる"),
             ("被動", "こ", "られる"), ("使役", "こ", "させる"), ("意向", "こ", "よう"), ("命令", "こ", "い"), ("假定", "く", "れば"), ("たら", "き", "たら")]
        return [[k, W + t, Q + y + t] for k, y, t in f if v.get("will", True) or k in ("ます形", "て形", "た形", "ない形", "假定", "たら")]
    else:
        end = r[-1]; a, i, _, e, o = ROWS[end]; te = "って" if r.endswith("いく") and "行" in w else TE[end]
        special = r.endswith(("くださる", "なさる", "いらっしゃる", "おっしゃる", "ござる"))
        ta = te[:-1] + ("だ" if te[-1] == "で" else "た")
        b = [("ます形", ("い" if special else i) + "ます"), ("て形", te), ("た形", ta), ("ない形", a + "ない")]
        x = [("可能", e + "る"), ("被動", a + "れる"), ("使役", a + "せる"), ("意向", o + "う"), ("命令", "い" if special else e)]
        cut, ba, ta = 1, e + "ば", ta + "ら"
        if r == "ある": return [["ます形", w[:-1] + "ります", "あります"], ["て形", w[:-1] + "って", "あって"], ["た形", w[:-1] + "った", "あった"],
                               ["ない形", "ない", "ない"], ["假定", w[:-1] + "れば", "あれば"], ["たら", w[:-1] + "ったら", "あったら"]]
    return mk(cut, b + (x if v.get("will", True) else []) + [("假定", ba), ("たら", ta)])
