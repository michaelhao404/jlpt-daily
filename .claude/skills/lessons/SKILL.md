---
name: lessons
description: 產生日文課程並發布到 GitHub Pages，用法 /lessons 5（這次寫 5 課）
disable-model-invocation: true
---
這次要寫的課數：$ARGUMENTS（沒填就是 3，最多 7）。

照 AGENTS.md「每次執行的步驟」一課一課寫，步驟 1 一律用 `python tools/next.py --until 540`，寫滿指定課數就停。每寫完一課就執行 `python tools/publish.py` 發布，再寫下一課。

不要派 subagent 同時寫多課，因為後一課要避開前一課教過的單字。
結束時只要回報：這次寫了第幾天到第幾天、有沒有音檔失敗，並提醒先執行 /clear 再寫下一批。
