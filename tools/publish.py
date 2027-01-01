"""檢查課程 → 產生 HTML → git commit/push。檢查沒過就不會發布。用 --no-push 只在本機產生。"""
import itertools, json, re, subprocess, sys
from collections import Counter
from common import *
import audio
# 只存在於簡體、日文也不使用的字
SIMP = set("这说们时对单词语练习发汉读听问题个为动过还进样让从给应该认识经济现实际构组织总结")

def zh_fields(L):
    for v in L["vocab"]: yield v["zh"]; yield v["exzh"]; yield from (x[2] for x in v["rel"])
    for g in L["grammar"]:
        yield g["meaning"]; yield from g["use"]; yield g.get("note", ""); yield from (x["why"] for x in g["wrong"])
        for e in g["examples"]: yield e["zh"]
    if "reading" in L: yield from L["reading"]["zh"]; yield from (x[2] for p in L["reading"]["notes"] for x in p)
    for k in ("cloze", "info"): yield from L.get(k, {}).get("zh", [])
    for q in L["quiz"]:
        yield q["ex"]; yield q["zh"]; yield from q.get("optzh") or []; yield from (x[2] for x in q["more"]); yield from (a["zh"] for a in q.get("audio") or [])

def check(n, p, seen):
    err = []
    try: L = load(n)
    except Exception as e: return None, [f"JSON 無法解析：{e}"]
    try:
        for k in ("day", "level", "type"):
            if L[k] != p[k]: err.append(f"{k} 應為 {p[k]}，現在是 {L[k]}")
        if not L["title"]: err.append("缺 title")
        want = {"lesson": VOCAB[p["level"]], "pack": PACK_VOCAB, "review": 0}[p["type"]]
        if len(L["vocab"]) != want: err.append(f"單字應有 {want} 個，現在 {len(L['vocab'])} 個")
        for v in L["vocab"]:
            for k in ("w", "r", "pos", "zh", "ex", "exzh"):
                if not v.get(k): err.append(f"單字 {v.get('w')} 缺 {k}")
            if re.search(r"[\u4e00-\u9fff{}|]", v["r"]): err.append(f"單字 {v['w']} 的 r 只能是假名")
            c, pos = v.get("conj"), v["pos"]
            if c is not None and c not in CONJ: err.append(f"單字 {v['w']} 的 conj 只能是 {CONJ} 或 null")
            if ("動詞" in pos or "する" in pos or "形容詞" in pos) and not c: err.append(f"單字 {v['w']} 要填 conj")
            if c in ("一類", "二類", "する", "来る") and "will" not in v: err.append(f"單字 {v['w']} 要填 will（true／false）")
            if c == "一類" and v["r"][-1] not in ROWS or c == "二類" and not v["r"].endswith("る") or c == "い" and not v["r"].endswith("い") or c == "来る" and not v["r"].endswith("くる"): err.append(f"單字 {v['w']} 的 conj 與讀音不符")
            if len(v["rel"]) < 3 or any(len(x) != 3 for x in v["rel"]): err.append(f"單字 {v['w']} 的 rel 要至少 3 筆 [類別, 詞, 中文]")
            if v["w"] in seen: err.append(f"單字 {v['w']} 在第 {seen[v['w']]} 天教過，請換一個")
            seen.setdefault(v["w"], n)
        names = [g["name"] for g in L["grammar"]]
        if p["type"] == "lesson" and names != p["grammar"]: err.append(f"文法應為 {p['grammar']}，現在是 {names}")
        if p["type"] == "pack" and (names or "reading" in L): err.append("單字包的 grammar 要是空陣列，且不要有 reading")
        if p["type"] == "review" and not 2 <= len(names) <= 4: err.append("複習日的文法比較要 2～4 則")
        for g in L["grammar"]:
            for k in ("meaning", "form", "use", "wrong"):
                if not g.get(k): err.append(f"文法 {g['name']} 缺 {k}")
            if any(len(x) != 3 for x in g["form"]): err.append(f"文法 {g['name']} 的 form 每列要有 [類別, 接續, 例子]")
            if any("[[" not in e["ja"] for e in g["examples"]): err.append(f"文法 {g['name']} 的例句要用 [[ ]] 標出文法部分")
            if len(g["examples"]) < 3: err.append(f"文法 {g['name']} 例句少於 3 句")
        if p["type"] != "pack":
            R = L["reading"]
            if not R.get("title"): err.append("閱讀缺標題 reading.title")
            if len(R["text"]) != len(R["zh"]): err.append("閱讀的日文段落數與中譯段落數不同")
            if len(R["notes"]) != len(R["text"]) or any(len(p) < 4 or any(len(x) != 3 for x in p) for p in R["notes"]): err.append("閱讀每段要有至少 4 筆 notes [類別, 詞句, 說明]")
            size, (lo, hi) = len("".join(map(plain, R["text"]))), READ_LEN[p["level"]]
            if not lo <= size <= hi: err.append(f"閱讀長度 {size} 字，應為 {lo}～{hi}")
        need = {"lesson": QUIZ, "pack": QUIZ_PACK, "review": QUIZ_REVIEW}[p["type"]]
        got = Counter(q["type"] for q in L["quiz"])
        if got != Counter(need): err.append(f"題型數量應為 {need}，現在是 {dict(got)}")
        for t, k in (("克漏字", "cloze"), ("情報檢索", "info")):
            if t in got:
                x = L.get(k) or {}
                if not (x.get("title") and x.get("text") and x.get("zh")): err.append(f"有{t}題就要有 {k}：{{title, text:[...], zh:[...]}}")
        for i, q in enumerate(L["quiz"], 1):
            m = 3 if q["type"] == "即時應答" else 4
            if len(q["opts"]) != m or len({plain(o) for o in q["opts"]}) != m: err.append(f"第 {i} 題要有 {m} 個不同選項")
            if type(q["a"]) is not int or not 0 <= q["a"] < m: err.append(f"第 {i} 題 a 要是 0～{m - 1}")
            if not q.get("ex"): err.append(f"第 {i} 題缺解析 ex")
            if q["type"] in ("讀音", "漢字") and "[[" not in q["q"]: err.append(f"第 {i} 題要用 [[ ]] 標出考的詞")
            if q["type"] == "排序" and "★" not in q["q"]: err.append(f"第 {i} 題排序題要有 ★")
            if q["type"] == "排序" and "★" in q["q"] and q.get("full"):
                slot = re.findall("＿+|★", q["q"]).index("★")
                hit = re.search(r"\[\[(.*?)\]\]", plain(q["full"].replace("[[", "〔〔").replace("]]", "〕〕")).replace("〔〔", "[[").replace("〕〕", "]]"))
                body = plain(q["full"].replace("[[", "").replace("]]", ""))
                orders = [o for o in itertools.permutations(range(4)) if "".join(plain(q["opts"][k]) for k in o) in body]
                if not orders or not any(o[slot] == q["a"] for o in orders) or not hit or hit[1] != plain(q["opts"][q["a"]]):
                    err.append(f"第 {i} 題排序：a、full 的 [[ ]] 與 ★ 的位置對不起來")
            if not q.get("zh"): err.append(f"第 {i} 題缺中文翻譯 zh")
            if len(q.get("more") or []) < 2 or any(len(x) != 3 for x in q["more"]): err.append(f"第 {i} 題的 more 要至少 2 筆 [類別, 詞句, 說明]")
            if q["type"] in ("語彙", "近義", "用法", "讀解", "情報檢索", "聽解", "即時應答") and not q.get("optzh") or q.get("optzh") and len(q["optzh"]) != m: err.append(f"第 {i} 題要有 {m} 個選項的中譯 optzh，順序與 opts 相同")
            if q["type"] == "排序" and not q.get("full"): err.append(f"第 {i} 題排序題要有完整句子 full")
            if any(not a.get("zh") for a in q.get("audio") or []): err.append(f"第 {i} 題 audio 每句要有中譯 zh")
            if q["type"] in ("聽解", "即時應答") and not all(a.get("s") and a.get("t") for a in q.get("audio") or [{}]): err.append(f"第 {i} 題要有 audio")
        raw = json.dumps(L, ensure_ascii=False)
        for b, r in RUBY.findall(raw):
            if not re.search(r"[\u4e00-\u9fff々]", b) or re.search(r"[\u4e00-\u9fff]", r): err.append(f"假名標注有誤：{{{b}|{r}}}")
        if re.search(r"\{[^{}\":|]*\}|\{[^{}\":]*\|[^{}]*\|", raw.replace("{}", "")): err.append("有不完整的 {漢字|かな} 標注")
        bad = {c for z in zh_fields(L) for c in z if c in SIMP}
        if bad: err.append("中文說明出現簡體字：" + "".join(sorted(bad)))
    except (KeyError, TypeError, AttributeError, IndexError) as e:
        err.append(f"缺少欄位或型別錯誤：{e!r}")
    return L, err

def embed(tpl, **kw):
    for k, v in kw.items():
        tpl = tpl.replace(f"/*{k}*/null", json.dumps(v, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
    return tpl

def git(*a): return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")

def main():
    days, seen, good, failed = plan(), {}, [], False
    for n in existing():
        if n > len(days): continue
        L, err = check(n, days[n - 1], seen)
        if err: failed = True; print(f"✗ 第 {n} 天"); [print("   - " + e) for e in err]
        else: good.append(L)
    if failed: print("請修正後再執行一次，尚未發布。"); raise SystemExit(1)
    css = (ROOT / "templates/style.css").read_text(encoding="utf-8")
    js = (ROOT / "templates/common.js").read_text(encoding="utf-8")
    T = lambda f: (ROOT / "templates" / f).read_text(encoding="utf-8").replace("/*CSS*/", css).replace("/*JS*/", js)
    lesson, index, last = T("lesson.html"), T("index.html"), max((L["day"] for L in good), default=0)
    missing = audio.build(good, DOCS / "audio")
    for L in good:
        L["quiz"].sort(key=lambda q: TYPES.index(q["type"]))
        for v in L["vocab"]: v["forms"] = conjugate(v)
        aud = {k + t: h for k, t, h in audio.clips(L) if (DOCS / "audio" / f"{h}.mp3").exists()}
        html = embed(lesson, LESSON=L, LAST=last, AUD=aud).replace("<title>", f"<title>第{L['day']}天 {plain(L['title'])}｜", 1)
        (DOCS / f"day-{L['day']:03d}.html").write_text(html, encoding="utf-8")
    meta = [[L["day"], L["level"], L["type"], plain(L["title"]), [g["name"] for g in L["grammar"]]] for L in good]
    words = {L["day"]: [[v["w"], v["r"], v["zh"], v["ex"], v["exzh"], audio.name("f", v.get("say", v["w"])), audio.name("f", plain(v["ex"]))] for v in L["vocab"]] for L in good if L["vocab"]}
    span = {lv: sum(d["level"] == lv for d in days) for lv in LEVELS}
    (DOCS / "index.html").write_text(embed(index, META=meta, WORDS=words, SPAN=span), encoding="utf-8")
    print(f"✓ 檢查通過，已產生 {len(good)} 課")
    if missing: print(f"! 有 {missing} 個音檔沒做成功（多半是網路問題），再執行一次就會補上，課程內容不用改。")
    if "--no-push" in sys.argv: return
    if not (ROOT / ".git").exists() or not git("remote").stdout.strip():
        print("尚未設定 GitHub，只在本機產生（開 docs/index.html 可預覽）。"); return
    git("add", "-A")
    if git("diff", "--cached", "--quiet").returncode:
        r = git("commit", "-m", f"lesson: day {last}")
        if r.returncode: print("✗ commit 失敗：" + r.stdout + r.stderr); raise SystemExit(1)
    r = git("push", "-u", "origin", "HEAD")
    if r.returncode: print("✗ push 失敗：" + r.stderr); raise SystemExit(1)
    print("✓ 已推送到 GitHub，網站約 1～2 分鐘後更新。")
main()
