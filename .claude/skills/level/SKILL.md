---
name: level
description: 一次寫完一整個級數並發布，用法 /level N4
disable-model-invocation: true
---
目標級數：$ARGUMENTS（沒填就是 N4；只接受 N4、N3、N2、N1）。一路寫到該級數最後一天，中間不用問使用者要不要繼續。

重複以下步驟：
1. 執行 `python tools/next.py --until 級數 --brief`。輸出以 `DONE` 開頭就跳到「收尾」。它會把這一課的要求存到 `brief.txt`，你不用讀那個檔案。
2. 派一個新的 `lesson-writer` subagent 寫這一課，告訴它是第幾天和檔名。等它完成才往下做。
3. 執行 `python tools/publish.py --no-push`。出現 ✗ 就派新的 `lesson-writer`，附上完整錯誤訊息請它修正，再檢查一次。同一課修三次還沒過，就停下來告訴使用者。
4. 每完成 5 課，執行一次 `python tools/publish.py` 發布。
5. 用一行告訴使用者進度（例如「第 8／46 天完成」），回到步驟 1。

規則：
- 一次只能派一個 subagent。後一課要避開前一課教過的單字，不能同時寫。
- 你自己不要寫課程，也不要把課程內容讀進這個對話，避免對話變長。
- 不可以寫程式套模板大量產生內容。
- 指令單獨執行，不要加 `cd` 或用 `&&` 串接，否則會一直跳出權限詢問。

收尾：執行 `python tools/publish.py`，有音檔沒成功就再執行一次，最多三次。然後回報寫到第幾天、有沒有音檔失敗。
