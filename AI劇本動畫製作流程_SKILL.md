---
name: ai-script-animation
description: 把劇本（話劇、故事、繪本台詞）做成 3D 動畫電影感的短片：Gemini／Flow(Veo) 生畫面、ElevenLabs 配音對嘴形、Claude 剪接驗收、Drive＋LINE 交付。James 說「把劇本做成動畫」「Click Clack Moo 那套流程」時使用。
---

# 劇本 → AI 動畫短片（Click, Clack, Moo 流程）

把一份劇本做成「台詞一字不差、角色嘴形對字、有英文字幕」的 3D 動畫短片，最後用 Drive 連結發到 LINE 群組。這份流程由《Click, Clack, Moo: Cows That Type》實作（v2→v5）整理而來。

## 分工

| 角色 | 負責 |
|---|---|
| James | 給劇本與要求、看片、做決定（造型、嘴形、音樂、旋律） |
| Claude（雲端工作區） | 拆鏡頭、寫提示詞、遙控瀏覽器、剪接合成、品質檢查、發送、寫接棒檔 |
| Google Drive | 中繼站：任務單、素材、log、成品、接棒檔（Claude 接棒中心） |
| Mac mini | 執行端：任務小程式（輪詢 Drive 任務資料夾）、Chrome（Gemini／Flow）、ElevenLabs 金鑰 |
| Google AI | Gemini 角色設計圖、Flow 圖片（場景首圖）、Flow Veo 影片（含嘴形與原聲）、Gemini Lyria 配樂 |
| ElevenLabs | 角色固定聲音（文字轉語音）、聲音轉換（照 Veo 原聲節奏換聲＝嘴形對上） |
| Cloudflare Worker（line-relay） | LINE 官方帳號的轉接中樞；金鑰存在 Cloudflare 加密設定 |
| LINE | 官方帳號把成品連結發到指定群組 |

## 流程

### 1. 規劃
- 劇本逐句編號（例：64 句），每句定：說話者、場景、運鏡、要不要開口。
- 在接棒中心開接棒檔（`各任務分流/{專案}_接棒.md`），之後每個階段都更新。

### 2. 畫面（Mac mini 的 Chrome，Claude in Chrome 遙控）
1. **Gemini** 生角色設計圖，James 確認造型後固定使用（只用原創角色，不要畫既有作品的角色）。
2. **Flow 圖片模式**：角色當素材放進場景，產生每個場景的首圖（免費）。
3. **Flow 影片模式（Veo）**：用首圖當起始畫面，8 秒一個鏡頭，提示詞寫清楚「誰說什麼台詞、一字不差、Only these words」。
4. 唱歌或超過 8 秒：編輯器 Add clip → **Extend**（4～8 秒）接著唱完；要指定旋律就在提示詞寫「to the exact traditional melody of …」。
5. **下載一定要真的滑鼠點擊**（JS 觸發的下載不會落地）；Chrome 需允許 flow.google.com 自動下載多個檔案。
- 額度：Veo 一支約 10、Extend 8 秒約 24；圖片免費。

### 3. 搬運（雲端 ⇄ Drive ⇄ Mac mini）
- Claude 的工作區在雲端沙盒，碰不到 Mac mini 檔案、也連不到多數網站，所以用 Drive 當郵差：
  - Claude 把 `jobNN_xxx.json`（要跑哪支程式＋參數）放進 Drive 任務資料夾 → Mac mini 任務小程式執行 → log 與 `.done` 寫回 Drive。
  - 下載檔：Mac mini 的搬檔程式把 ~/Downloads 新檔（影片、圖、mp3）搬進 Drive。
  - 大檔：切 3MB 小段上傳，Mac mini 合併並比對 sha256。
- Drive 連接器單檔下載約 10MB 上限。

### 4. 聲音
1. **ElevenLabs 文字轉語音**：每個角色固定一個聲音；多人合唱＝一條主聲＋變調複製疊出來，才會整齊。
2. **ElevenLabs 聲音轉換（Speech-to-Speech）**：把 Veo 原聲那段丟進去換成角色聲音，時間點保留，嘴形自然對上。在 Mac mini 執行，金鑰只放在 Mac mini（不印出、不進程式碼）。
3. **逐字驗收**：語音辨識比對劇本，多字、漏字、變怪聲就退件，那句改用「自動對拍」（把配音伸縮對齊 Veo 的說話段）。
4. 額度用完：等每月重置（查 `/v1/user/subscription` 的 next_character_count_reset_unix），先不加購。

### 5. 後製（Claude 在雲端用 ffmpeg）
- 每個鏡頭：配音放到角色開口的時間點；畫面比台詞短就**補幀慢動作**，不要停格；疊電影式英文字幕（說話者標籤、重點字上色）。
- **配音定位用 numpy 先放好再混音**——ffmpeg 6.1 的 adelay／apad 會把配音全推到鏡頭開頭，造成「嘴形慢半拍」（v5 才抓到）。
- 背景音樂：Gemini → 工具 → Create music（Lyria），選 Instrumental、真樂器、無鼓點起伏；整部片一條連續音樂，唱歌段自動淡出，音量在對白下面（約 0.30）。
- 結尾字卡、全片串接。

### 6. 品質檢查（交件前一定跑）
- 凍結偵測（看 1080p 原檔，720p 壓縮會誤報）。
- 每句配音 vs Veo 原聲的開口時間量測。
- 語音辨識全片台詞覆蓋率。
- 片長、音量、唱歌段旋律（旋律要請 James 聽，程式量不準）。

### 7. 交付
1. 輸出 720p mp4 → 分段上傳 Drive → Mac mini 合併 → 設「知道連結的人可檢視」。
2. 先給 James 看；他說可以才發 LINE。
3. LINE 連接器 `send_line`：指定群組（該群的官方帳號會自動選），送文字＋連結。LINE 不能直接傳檔，一律傳連結。
4. 更新接棒檔。

## Cloudflare（line-relay）這段
- 一個 Worker 管所有 LINE 官方帳號；各帳號金鑰、Claude API 金鑰都放 Cloudflare Secrets。
- Claude → 群組：主動推播。群組 → 機器人：家人 @ 機器人，Worker 收訊息、請 Claude 回答再回覆。
- 程式放 GitHub，推到 main 後 Cloudflare 1～2 分鐘自動部署；推播前可用 check_quota 看當月額度（push 依收件人數扣）。

## 常見問題與解法
| 症狀 | 原因 | 解法 |
|---|---|---|
| 畫面卡一下、停格 | 鏡頭比台詞短，最後一格被定住 | 補幀慢動作；剪掉 Veo 開頭靜止的 0.4 秒 |
| 換鏡頭音樂會跳 | 每個鏡頭各切一段音樂 | 整部一條連續音樂 |
| 音樂像 MIDI | 程式合成 | Lyria 生真樂器配樂 |
| 嘴形慢半拍 | ffmpeg adelay 沒生效 | numpy 定位配音 |
| 歌唱一半被切 | Veo 一支只有 8 秒 | Flow Extend 延長 |
| 歌旋律不對 | 提示詞沒指定曲調 | 寫明「exact traditional melody of …」，請 James 試聽確認 |
| 下載沒落地 | JS 觸發 | 真的滑鼠點擊 |
