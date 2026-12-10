---
name: ai-script-animation
description: 使用 Google Flow（圖片首圖 + Veo 動態鏡頭）搭配本機中文神經網路旁白（edge-tts）、連續背景音樂與 ffmpeg 後製，將課程教材或劇本製作成電影感科普／動畫短片。適用於本機 Windows + Antigravity 環境製作 1–2 分鐘前導短片或教學影片。
---

# 劇本 → Google Flow 電影感科普／動畫短片製作流程

將教學教材或逐句劇本，改編並製作成「畫面具電影與科普紀錄片質感、中文旁白自然準確、無停格、有電影式繁中字幕與連續配樂」的短片。
本流程由原《Click, Clack, Moo》遠端協作流程改造而來，移除 Mac mini、Google Drive 郵差、ElevenLabs 與 LINE 推播，全面改為 **Windows 本機 + Antigravity 瀏覽器遙控 Google Flow + 本機 Python／edge-tts／ffmpeg** 的一站式製作流程。

---

## 角色與工具分工

| 角色／工具 | 負責項目 |
| --- | --- |
| 製作人（使用者／老師） | 確認短片篇幅與視覺風格、在 Chrome 登入 Google Flow 帳號、審核關鍵畫面與最終試聽驗收 |
| Antigravity 主代理 | 精煉逐句劇本、拆解 8–12 支分鏡與英文提示詞（含統一 Style Bible）、撰寫時間軸與合成腳本、執行品質檢查 |
| Antigravity 瀏覽器代理（Browser） | 直接遙控 Chrome 開啟 Google Flow（`https://labs.google/fx/tools/flow`），操作圖片模式與 Veo 影片模式，並以**真實滑鼠點擊**下載成品 |
| Google Flow（Imagen + Veo） | **圖片模式**生場景首圖（定調構圖與風格）；**Frames to Video（Veo）**由首圖生成 16:9 動態鏡頭（每支約 8 秒）；必要時以 **Extend** 延長 |
| 本機旁白（`edge-tts`） | 使用微軟神經網路語音（預設 `zh-TW-HsiaoChenNeural`，語速 `-6%`）逐句輸出 44.1 kHz 單聲道 wav；離線備援 Windows SAPI |
| 背景配樂（BGM） | 優先使用 Gemini Lyria 生成無鼓點起伏的真樂器配樂；離線或未取得時，以本機 Python 合成柔和連續環境弦樂墊音（Ambient Pad）備援 |
| 本機後製（Python + numpy + PIL + ffmpeg） | 整理下載素材、裁去 Veo 開頭靜止段、動態對齊旁白長度（補幀／調速不卡格）、numpy 精準定位旁白、疊加電影式字幕與章節標題卡、輸出 1080p／720p MP4 與 SRT |

---

## 標準目錄結構

以專案內的獨立子資料夾運作（例如 `video/flow_trailer/`），避免覆蓋既有教學長片：

```text
flow_trailer/
├── storyboard.json     # 逐句劇本、分鏡表、Style Bible、Flow 英文提示詞
├── build.py            # 一鍵執行：配音 → 時間軸 → BGM → 鏡頭對齊與合成
├── qc.py               # 交件前品質檢查（或共用上層 video/qc.py）
├── assets/
│   ├── frames/         # Google Flow 圖片模式產出的場景首圖（s01.png …）
│   ├── clips/          # Google Flow Veo 下載的原始鏡頭（s01.mp4 …）
│   └── bgm.wav         # 連續背景音樂
├── build/
│   ├── lines.json      # 送給 edge-tts 的逐句清單
│   ├── voice/          # 每句配音 .wav 與快取 .txt
│   ├── narration.wav   # numpy 定位完成的整條旁白音軌
│   ├── timeline.json   # 每個鏡頭與每句台詞的精準起訖秒數
│   └── shots/          # 調速、裁切、疊字後的分鏡影片
└── out/
    ├── <片名>.mp4      # 最終成片（1080p / 720p）
    ├── <片名>.srt      # 對應外掛字幕檔
    └── <片名>_縮圖.jpg  # 品質檢查用縮圖總覽
```

---

## 六階段製作流程

### 階段 1：劇本精煉與分鏡規劃（Planning）

1. **控制篇幅與額度**：前導精華短片建議 **1–2 分鐘、8–12 支鏡頭**（每支鏡頭對應 1–2 句旁白，時長約 6–10 秒），兼顧敘事節奏與 Google Flow 額度。
2. **字幕與讀法分離**：台詞延用 `{字幕|讀法}` 語法（例：`{0.1 mGal|零點一毫伽}`、`{CG-6|C G 6}`），讓畫面字幕專業、配音讀音自然。
3. **建立 Style Bible（視覺聖經）**：先定好全片統一的視覺錨點（色調、光線、鏡頭語言、材質質感），寫進每一支鏡頭的英文提示詞，確保不同鏡頭剪在一起風格一致。
4. **科普／教學影片提示詞鐵則**：
   - **禁止讓 Flow 生成任何文字、數字、公式或地圖標籤**（一律加上 `no text, no letters, no numbers, no UI, no labels, no watermark`）。
   - 所有中文片名、章節標記、數據與公式，都在後製階段用 PIL / ffmpeg 精準疊加。
   - **資料與隱私紅線**：台詞不放人名個資（`edge-tts` 會送文字到微軟伺服器）；只採用已發表案例，絕不納入未公開研究或考題解答。

---

### 階段 2：先配音、排時間軸（Audio-First Timing）

先合成旁白再做剪接，每個鏡頭就知道「實際需要幾秒」，徹底避免畫面比台詞短或停格：

1. 用 `video/tts_neural.py`（`zh-TW-HsiaoChenNeural`、語速 `-6%`）逐句合成 `44.1 kHz / mono / 16-bit` wav。
2. 用 **numpy 陣列索引**把每句配音放進整條 `narration.wav`（開頭留白 `0.5–0.8s`、句間 `0.35s`、鏡頭轉場緩衝 `0.4–0.6s`）。
   - ⚠️ **不要用 ffmpeg `adelay` / `apad` 拼多句旁白**，避免時間偏移與不同步。
3. 產出 `timeline.json` 與 `.srt`，確認每支鏡頭的目標時長（`target_duration`）。一般 8 秒 Veo 鏡頭可自然涵蓋 **6–9.5 秒** 的旁白（透過裁切頭尾或微調 0.85x–1.15x 速度）；超過 11 秒的鏡頭則在 Flow 使用 **Extend** 或拆成兩支分鏡。

---

### 階段 3：Google Flow 畫面生成（Browser 遙控本機 Chrome）

由 Antigravity 呼叫 `browser` subagent 開啟本機 Chrome 前往 **Google Flow**（`https://labs.google/fx/tools/flow`）：

1. **登入檢查**：若頁面要求登入 Google 帳號或額度不足，瀏覽器代理立即暫停並請使用者在畫面上登入，再從同一分頁繼續。
2. **建立專案**：新建 Flow Project（例如 `Gravity Exploration Trailer`），確認輸出比例為 **16:9 Landscape**。
3. **兩段式生成（建議）或直接 Text-to-Video**：
   - **方法 A（首圖定調 → Frames to Video，一致性最高）**：先用 Flow **圖片模式（Imagen）** 生成各鏡頭首圖，構圖與色調滿意後，送入 **Frames to Video（Veo）** 加入運鏡指令生成動態影片。
   - **方法 B（Veo Text-to-Video，速度快、省步驟）**：針對不需固定角色臉部的純科普紀錄片與 3D 視覺化鏡頭，可直接用包含完整 Style Bible 的英文提示詞在 **Veo（Fast / Quality）** 生成 8 秒 16:9 鏡頭；若單支鏡頭品質不佳或出現亂碼文字，只重抽該鏡頭。
4. **延長鏡頭（需要超過 8 秒時）**：進入 Flow 剪輯器點選 **Add to scene → Extend**，延長 4–8 秒，避免後製硬拉慢動作導致不自然。
5. **真實滑鼠點擊下載**：
   - 必須用瀏覽器真實點擊下載按鈕（720p/1080p Original），**不要透過 JS 觸發下載**。
   - 確認 Chrome 允許 `labs.google` 自動下載多個檔案。
   - 下載落地至本機 `%USERPROFILE%\Downloads\` 後，立即由主代理搬移並重新命名至 `assets/clips/s01.mp4` … `sNN.mp4`。

---

### 階段 4：背景音樂（BGM）準備

1. **優先方案**：在 Gemini → Create Music（Lyria）生成一段 2 分鐘以上、**Instrumental、真樂器（鋼琴＋溫暖弦樂／電影科普紀錄片質感）、無強烈鼓點起伏** 的連續音樂，存為 `assets/bgm.wav`。
2. **本機備援方案**：若無法使用 Lyria，以 Python（numpy + scipy）生成一條 44.1 kHz 立體聲、帶慢速和聲演進與低通濾波的電影感環境墊音（Ambient Cinematic Pad），確保**整部片是一條連續不斷的音樂**，絕不隨鏡頭跳接。
3. **混音原則**：旁白為主（正規化至 `-16 LUFS`），背景音樂壓在旁白下方（約 `-22 dB` 至 `-24 dB`，或音量係數 `0.14–0.18`），片頭 1.5 秒淡入、片尾 2.5 秒淡出。

---

### 階段 5：本機後製合成（Python + PIL + ffmpeg）

每個鏡頭統一處理流程，確保電影感與零停格：

1. **裁除開頭靜止幀**：Veo 生成影片開頭常有約 `0.25–0.40 秒` 幾乎靜止，裁掉前 `0.35s` 讓切入立刻有動態感。
2. **動態對齊目標時長（禁止停格）**：
   - 若有效片段長於目標秒數：截取最流暢的區段，或微加速（最高 `1.15x`）。
   - 若有效片段短於目標秒數：用 `setpts` 微降速（建議不慢於 `0.78x`）並搭配 `minterpolate` 或流暢幀率轉換至 **24 fps**；若差距過大，寧可回 Flow 用 Extend 或補拍空鏡，絕不定格凍結。
3. **統一規格與轉場**：全部縮放裁切為 `1920×1080`（16:9）、`24 fps`、`yuv420p`，鏡頭之間以 `0.35–0.50 秒` `xfade=fade` 柔和交叉淡化，並加上極輕微底部暗角漸層（Bottom Vignette），讓白色字幕清楚易讀。
4. **疊加電影式字卡與繁中字幕**：
   - 片頭疊加主副標題字卡；章節切換於左上角顯示精簡章節標籤（如「01｜怎麼量？」）。
   - 底部以 PIL 繪製高解析抗鋸齒繁體中文字幕（微軟正黑體／思源黑體、柔和半透明深色底條、不遮主體、自動在標點處斷行），與 `narration.wav` 逐句完全同步。
   - 片尾加上重點整理字卡與收尾淡出。
5. **輸出成品**：
   - 主成片：`out/<片名>.mp4`（H.264 `crf 18`, AAC `192k`, `48 kHz`, `+faststart`）
   - 外掛字幕：`out/<片名>.srt`

---

### 階段 6：品質檢查與人工驗收（QC）

交件前一定執行自動化檢查腳本（`qc.py`）並檢視結果：

1. **規格確認**：`ffprobe` 確認 1920×1080（或 1280×720）、24 fps、H.264 + AAC 48 kHz 正常。
2. **畫面凍結偵測**：在原解析度跑 `freezedetect`（≥ 2.5–3.0 秒完全靜止即警示）。
3. **黑畫面偵測**：`blackdetect` 檢查除片頭片尾外不得有異常黑屏。
4. **聲音與響度檢查**：`silencedetect` 檢查無異常長時間靜音；`ebur128` 確認整體響度約 `-16 LUFS`、峰值不超過 `-1.0 dBFS`。
5. **縮圖總覽檢查**：產出 `out/<片名>_縮圖.jpg`，逐格檢視每個鏡頭構圖、字幕斷行、是否出現 AI 亂碼文字或破圖。
6. **人工聽覺驗收（不可省略）**：程式查不出專有名詞唸錯、破音或語氣突兀，**成品必須經人實際觀看與聆聽一次**才算正式完成。

---

## 常見問題與解法

| 症狀 | 原因 | 解法 |
| --- | --- | --- |
| 畫面裡出現怪異中文字或亂碼標籤 | Veo 提示詞提到圖表、數字或標記 | 提示詞明寫 `no text, no numbers, no labels, no watermark`，文字一律交給本機後製疊加 |
| 畫面卡一下、尾端停格 | 鏡頭比旁白短，最後一格被拉長定住 | 裁掉 Veo 開頭靜止 0.35s；微調速度補幀對齊，或回 Flow 用 Extend 延長 |
| 不同鏡頭風格跳躍、像拼湊 | 每個提示詞各自描寫畫風與光線 | 固定一段英文 Style Bible 複製到所有鏡頭；必要時先用 Flow 圖片模式統一首圖再轉影片 |
| 換鏡頭音樂會斷或跳拍 | 每個鏡頭各自混音樂 | 全片使用同一條連續 BGM 音軌，最後再與總旁白一次混音 |
| 旁白與字幕不同步、嘴形／畫面慢半拍 | ffmpeg `adelay` 濾鏡行為異常 | 改用 Python + numpy 以取樣點索引精準排入整條旁白音軌 |
| Flow 下載點了沒反應或找不到檔案 | 用 JS 觸發下載，或 Chrome 擋下多檔下載 | 改用真實滑鼠點擊下載鈕，並在 Chrome 允許 `labs.google` 下載多個檔案 |
| 專業名詞或數字唸錯（如「毫伽」「CG-6」） | 直接把字幕文字丟給 TTS | 在劇本使用 `{字幕|讀法}` 語法修正發音，並由人工試聽確認 |
