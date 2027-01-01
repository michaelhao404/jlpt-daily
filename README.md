# 每日日文 N4 → N1

課程共 540 天：N4 46 天、N3 130 天、N2 178 天、N1 186 天。每 7 天有一天是複習日。

## 一、第一次設定（約 10 分鐘）

需要 Python 3.9 以上、Git、[GitHub CLI](https://cli.github.com/)，以及 Claude 桌面 App。

1. 在 PowerShell 登入 GitHub（選 GitHub.com、HTTPS、用瀏覽器登入）：`gh auth login`
2. 打開 Claude 桌面 App 的 Code，環境選 **Local**，資料夾選這個 `jlpt-daily`，**Worktree 保持關閉**。
3. 輸入 `/setup`。它會安裝日文語音套件、建立**公開**的 `jlpt-daily` repository、推送並開啟 GitHub Pages，最後給你網址。
4. 用手機打開網址，選瀏覽器的「加入主畫面」。先按喇叭確認是日文。

## 二、產生課程

- **試寫一課：**`/lessons 1`
- **一次寫完整個級數：**開新的對話，權限模式選 **Accept edits**，輸入 `/level N4`。每一課由新的 subagent 撰寫，每 5 課發布一次。
- 碰到用量上限或中斷，等用量恢復後再輸入一次 `/level N4`，會從還沒寫的那課接下去。
- 執行期間電腦不要睡眠，App 不要關。
- 寫完 N4 後換成 `/level N3`、`/level N2`、`/level N1`。

想改內容風格就直接跟 Claude 說，例如「以後閱讀多一點科技主題，寫進 AGENTS.md」。

**用終端機版 Claude Code 的話**，也可以執行 `python tools/batch.py N4`，碰到用量上限會自動等待重試。

## 三、進度同步（選用）
成績與單字複習記錄存在各自的瀏覽器裡。想讓手機和電腦共用，到 https://github.com/settings/tokens 建立只勾選 `gist` 的 classic token，在兩台裝置的目錄頁最下方「跨裝置同步」各貼一次。不要把 token 寫進這個資料夾，因為 repository 是公開的。

## 四、其他
- **從舊版換過來：**用新的檔案覆蓋整個資料夾。舊版 AI 寫的第 2 課以後欄位不同，請刪掉 `lessons` 裡 `day-001.json` 以外的檔案重寫。
- **改用 Antigravity：**它也讀得到 `AGENTS.md`，貼上「依照 AGENTS.md 寫課程，這次寫 5 課」即可。
- **換聲音：**改 `tools/audio.py` 的 `VOICE`，再執行 `publish.py`，所有音檔會重做。
- **改文法順序與主題：**`syllabus.txt`。已發布的課對應到的項目不要動。
- **改每課單字數、題數：**`tools/common.py`。
- **改畫面：**`templates/`，改完執行 `python tools/publish.py` 會重新產生所有網頁。
