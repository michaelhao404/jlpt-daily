---
name: setup
description: 第一次設定：安裝語音套件、建立 GitHub repository、開啟 GitHub Pages
disable-model-invocation: true
---
使用者執行這個指令，就代表同意建立名為 jlpt-daily 的公開 repository，並把這個資料夾推上去。

0. 確認 `python --version` 能用。找不到的話，看看 `%USERPROFILE%\anaconda3\python.exe` 在不在，在的話請使用者把 `anaconda3` 和 `anaconda3\Scripts` 加進使用者環境變數 PATH，再重開 App。
1. 執行 `python -m pip install edge-tts`。
2. 執行 `python tools/setup_github.py`。
3. 如果它說缺少 Git 或 GitHub CLI，問使用者能不能用 winget 安裝（`winget install --id Git.Git`、`winget install --id GitHub.cli`），裝好後請使用者完全關閉並重開 Claude 桌面 App，再執行 /setup。
4. 如果它說尚未登入 GitHub，請使用者自己在 PowerShell 或 App 內建的 Terminal 執行 `gh auth login`（選 GitHub.com、HTTPS、用瀏覽器登入），完成後再執行第 2 步。不要代替使用者登入，也不要索取 token。
5. 完成後告訴使用者網址，以及手機可用瀏覽器的「加入主畫面」。提醒先按喇叭確認是日文語音。
