# 指紋紋路萃取 — 原型 (Fingerprint-to-Engraving Prototype)

把客人拍的指紋採印照，即時處理成「黑白分明、線條清楚」的指紋紋路圖，供銀飾雕刻使用。
**全程純前端、影像不離開瀏覽器。** 對應 SPEC v0.1。

🔗 **線上版**：<https://huangchingfeng.github.io/fingerprint-engraving/>

---

## 一、怎麼跑（本機）

這是**單頁靜態網站**，但因為要載入 `vendor/opencv.js` 並讀取 canvas 像素，**必須用 http(s) 開啟，不能用 `file://` 直接點開**（會被瀏覽器同源政策擋住）。

```bash
cd fingerprint-engraving
python3 -m http.server 8099
# 瀏覽器開 http://localhost:8099
```

手機測試：手機和電腦連同一個 Wi-Fi，開 `http://<電腦區網IP>:8099`。
（iOS Safari 要用相機，正式上線需 HTTPS；區網測試用上傳照片即可。）

## 二、部署（GitHub Pages，零後端）

已部署：repo `huangchingfeng/fingerprint-engraving`，GitHub Pages 指向 main branch root。
之後改完 `index.html` 只要 commit + push，1–2 分鐘自動更新上線。

`vendor/opencv.js`（10MB）已內含 base64 WASM，**不需要額外的 .wasm 檔，可離線運作**。

> ⚠️ 正式對外要用相機（`getUserMedia` / `capture`）一定要 **HTTPS**。GitHub Pages、Vercel 都自帶 HTTPS，沒問題。

---

## 三、檔案結構

```
fingerprint-engraving/
├── index.html              # 整個 App（HTML + CSS + JS，單檔）
├── vendor/
│   └── opencv.js           # OpenCV.js 4.x（WASM 內含，自包含、離線可用）
├── test-assets/
│   ├── make_synthetic.py   # 產生合成指紋測試圖的腳本
│   ├── synthetic-fingerprint.png        # 清晰版（驗證用）
│   └── synthetic-fingerprint-blurry.png # 模糊版（驗證模糊偵測用）
└── README.md
```

---

## 四、影像處理流程（pipeline）

`index.html` 內的 `processFingerprint()`，完全照 SPEC §5：

1. 轉灰階 → 2. 縮到工作解析度 → 3. GaussianBlur 去噪 → 4. **CLAHE 局部對比強化**
→ 5. **adaptiveThreshold 二值化** → 6. medianBlur 去斑 → 7. morphology OPEN（可選 CLOSE 補斷線）→ 輸出。

- **沒有做骨架化**（thinning），保留紋路寬度，符合雕刻需求。
- 每個 `cv.Mat` 都有 `.delete()`，無記憶體洩漏。
- CLAHE 用 `new cv.CLAHE()`（本 build 實測可用）；程式內建 `createCLAHE` → `equalizeHist` 後備鏈，換 build 也不會掛。

---

## 五、參數調校指南 ⭐（原型的核心任務）

UI 上所有參數都是**即時 slider**，拉動畫面立刻重算。預設值如下，**請拿真實採印照在現場微調**：

| 參數 | 預設 | 往上調 | 往下調 |
|---|---|---|---|
| CLAHE clipLimit | 2.0 | 對比更強、但放大雜訊 | 對比變弱、紋路變淡 |
| threshold blockSize | 19（奇數） | 線條變粗、糊成一團 | 線條變細、開始斷裂 |
| threshold C | 5 | 黑線變細、雜點變少 | 黑線變粗、雜點變多 |
| 工作解析度 | 640px | 更多細節、變慢 | 更快、細節變少 |
| Gaussian / median / morph kernel | 3 | 更乾淨、細節流失 | 保留細節、雜訊變多 |
| 模糊偵測門檻 | 100 | 更嚴格（擋掉更多照片） | 更寬鬆 |

### 模糊門檻校準 SOP（SPEC §7）
1. 準備 10–20 張「合格」與「不合格」採印照。
2. 每張在結果頁看「清晰度」數字（Laplacian 變異數，readout 區）。
3. 找一個能把兩群分開的值，填回「模糊偵測門檻」slider。
4. 把校準後的好數值寫進 `DEFAULTS`（`index.html` 開頭）。

### 調參小撇步
- **線條斷斷續續** → 開「補紋路斷裂（CLOSE）」，或把 blockSize 調大一點。
- **雜點太多** → 把 C 調大、median kernel 調到 5，或裁切框抓緊一點。
- **背景出現滿天星雜點** → 這是 adaptiveThreshold 在「平坦無紋路」區域的正常現象；**把裁切框只框住指紋本體**就會消失（不要框到大片空白紙）。

---

## 六、驗收狀態（SPEC §13）

以合成測試圖 + 自動化驗證（`window.__selfTest`）實測：

| # | 驗收項目 | 狀態 |
|---|---|---|
| 1 | 手機/桌機可拍照或上傳 | ✅ 拍照走 `capture=environment`、上傳走一般選檔；桌機/375px 手機版皆正常 |
| 2 | 合格照能輸出清楚連續紋路 | ✅ 合成清晰圖輸出黑比例 38%、線條連續高對比（真實採印照待現場校準預設值）|
| 3 | ≥3 參數即時可調（<1 秒） | ✅ CLAHE/blockSize/C 等即時重算，640px 處理約數十 ms |
| 4 | 模糊照跳「請重拍」 | ✅ 清晰圖 variance 175（通過）、模糊圖 variance 1.1（觸發橫幅）|
| 5 | 可下載 PNG（含反白） | ✅ 二值版 + 灰階版 + 反白切換，檔名帶時間戳 |
| 6 | 影像不離開瀏覽器 | ✅ 純前端、opencv.js 本地、無任何上傳 |

---

## 七、已知限制 / 給正式版的提醒

- **EXIF 旋轉**：部分手機直拍照片帶旋轉資訊，現代瀏覽器多半會自動轉正；若遇到躺平的照片，正式版可用 `createImageBitmap(file, {imageOrientation:'from-image'})` 處理。
- **拍照框取景**：原型用系統相機（`capture`），沒有自製半透明取景框。要 SPEC §8 那種「即時預覽 + 取景框」需改用 `getUserMedia`，行動裝置有相容性成本，列為正式版可選。
- **背景雜點**：見上方調參撇步，靠裁切解決即可，原型不額外做指紋遮罩。
- **下一步（SPEC §12）**：向量化輸出（potrace 轉 SVG 給雷雕）、Gabor 紋脊強化、自動框選、戒指/墜子套用預覽、個資同意與刪除流程。

---

## 八、隱私（SPEC §11）

原型純前端、不上傳，影像只在客人裝置上處理，先天規避大部分個資風險，介面也明確告知客人。
**一旦正式版要把指紋存回伺服器**，就進入《個資法》範圍：需要明確蒐集同意、加密儲存、保存期限與刪除機制——上線前請找法務確認一次。
