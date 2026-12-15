# HK Urban Atlas · 香港未來發展地圖

V0.3 Beta 2D.7 公開測試版。只提供已接入的政府工程及房屋資料。規劃及批圖不代表動工。工程配對、分類及設施辨識為本站推算。不同部門可分開記錄同一工程，數目為地圖項目數。資料不涵蓋全港工程、城規會申請、商場名單、預售及未定位鐵路計劃。簡化底圖及地名為 2026 年 12 月 14 日快照。

## Beta 2D.7 · 地圖操作

- 點擊頂部搜尋地點或發展項目。房屋、交通、民生、安老及規劃捷徑只篩選項目清單，保留地圖篩選。地點搜尋結果獨立顯示。
- 「此區」列出當前地圖範圍的發展。選定地點及半徑後，按「附近」保留圓形範圍。
- 「圖層」可切換區界、底圖、環評及建築噪音許可證，並設定發展類別、地區、年份及其他條件。「更多」提供分享、外觀、備份、資料狀態及授權。
- 資料格式及同步程序沿用 2D.4。完成打包後，可使用已安裝 Playwright 及 Chrome 或 Chromium 的環境執行 `python acceptance.py`，驗證桌面及手機操作。

## 使用及部署

以 Python 3.12 安裝 requirements.txt 後執行 `python verify.py`、`python environment.py`、`python pack.py` 及 `python -m http.server 8000 -d dist`。每次打包使用空的 dist 目錄，瀏覽 http://localhost:8000/ 。GitHub Pages 採用 GitHub Actions。推送 main、手動或每日香港時間約 06:37 排程時重新下載及驗證。只有 dist 目錄上線。更新通過驗證後，將公開工程快照、按月分組的 changes.json 及雜湊清單 manifest.json 一併提交到 main，再部署同一批資料。提交失敗會停止部署。開發前先同步 main。

安裝 `python -m pip install -r requirements.txt`，執行 `python build.py` 及 `python verify.py`。個別下載或驗證失敗時沿用相應來源的上次有效工程，建築署規劃及施工一併處理，房委會及休憩用地一併處理。所有工程來源失敗、成品含未知欄位或必要署名缺失時停止部署。若授權失效，先在 Pages 取消發布，再把 registry.json 的對應項目設為 SUSPENDED，重建及驗證後才恢復。歷史 Git、舊下載或第三方快取不會自動刪除。

## 來源

香港特別行政區政府及相關資料機構保留原有知識產權。詳見 registry.json 的來源目錄、機構及條款。APPROVED 是本站對指明用途的內部決定，並無政府背書。每次變更來源須人手覆核條款及對應 feeds.json 端點。僅採用正式資料，沒有 PDF 分析。只匯出 build.py 所選欄位。每項工程的 origin 指向 registry.json，位置所涉行政區由民政事務總署行政區分界推算，openSpace 及相關休憩設施標記另取 los，北都參考範圍取 north，樓宇事件號 53 至 56 對應屋宇署表 5.3 至 5.6。

- [DATA.GOV.HK](https://data.gov.hk/en/terms-and-conditions)
- [CSDI Portal](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC)
- [民政事務總署行政區界](https://data.gov.hk/tc-data/dataset/hk-had-json1-hong-kong-administrative-boundaries)
- [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 經 Geofabrik 香港摘錄。site/osm.json 為可機讀衍生資料庫，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。
- Leaflet 採用 BSD 2-Clause，完整條款見 site/index.html 的資料說明。

### 地標索引

數字政策辦公室 [地址搜尋服務](https://data.gov.hk/tc-data/dataset/hk-dpo-als_01-als) · 香港特別行政區政府 / DATA.GOV.HK。2026-12-14 取得官方二維地址，按同名屋苑及街址分組，採用不同地址點的算術平均。12,745 筆為地標紀錄，並非獨立屋苑數目。與每日工程同步分開維護。以官方 ALS-GeoJSON.zip 執行 `python landmarks.py ALS-GeoJSON.zip` 更新，核對後才發布。沒有匯出樓層、單位或原始識別碼。

### 詳細地圖
© Map from Lands Department · 香港特別行政區政府地政總署 · CSDI [地形圖](https://portal.csdi.gov.hk/csdi-webpage/apidoc/TopographicMapAPI)及[繁體中文標籤](https://portal.csdi.gov.hk/csdi-webpage/apidoc/MapLabelAPI)。自動模式於第 14 級起顯示，亦可選擇詳細模式（第 10 至 20 級）或簡圖。圖塊按視窗直接向官方服務請求，不打包或批量下載。標籤及建築輪廓由官方提供，並非測量或通行權證明。先載入建築物及道路，再逐格疊加地名。缺圖時保留簡圖，地名失敗不影響底圖。每次同時最多五個請求，失敗後最多自動重試三次，重新連線時可補回缺圖。按地圖上的提示可手動重試，或從簡化底圖切回自動模式。搜尋詞不傳送給地圖服務，但服務會收到 IP 及可視範圍的圖塊編號。

### Beta 2D.2

2026-12-14 22:23 香港時間的 1,207 項工程為比較基準。時間代表本站觀察時間。來源缺項會保留為待核實，不能單憑缺項判定已落成。測試可執行 `python journal_test.py`。地址及座別只顯示索引內可辨識的紀錄，距離按圖示位置估算。

收藏、備註、關注範圍和最近搜尋留在瀏覽器，清除網站資料前請在「更多」匯出備份，備份含私人資料。關注提示在網站內顯示。分享網址可包含地圖中心、選定位置、範圍和篩選，傳送前請核對。簡繁搜尋與 QR 碼使用 site/vendor.js 內的 OpenCC 字典及 qrcode-generator，授權資訊見檔案內文。

### Beta 2D.3 地圖及私隱

按 ◎ 單次定位，從「更多」啟動持續跟隨。長按或右擊地圖可手動選點。定位後暫停保存地圖中心直至返回全港。分享位置或儲存關注時會提醒。底圖請求可能讓服務提供者推算所查看的地區。定位採用 HTTPS 瀏覽器權限。收藏、已讀狀態及關注保存在此瀏覽器。網頁重開時檢查版本，程式及分拆資料按內容雜湊快取，沒有離線導航功能。

acceptance.py 在 dist 以 Chrome 及 Playwright 測試模擬定位與載入。isolation.py 在 CI 測試副本下載公開資料及模擬異常。部署後由 Public map check 核對公開頁面。

### Beta 2D.4 · 環境及施工

政府及相關機構擁有原資料的知識產權。© 香港特別行政區政府及相關機構 · 環境保護署 · [空間數據共享平台及使用條款](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC)。本站整理資料，並非官方地圖。

- [環評批准申請](https://data.gov.hk/en-data/dataset/hk-epd-tnteameiao-eia) 使用 epd_rcd_1694592602848_49157。每週檢查季度資料，只顯示代表點及申請編號年份。預設顯示與活躍工程全名配對的項目，可另開歷史及未配對資料。
- [已簽發的建築噪音許可證](https://data.gov.hk/en-data/dataset/hk-epd-rngteam-issued-construction-noise-permit) 使用 epd_rcd_1664940858993_72368。每日約香港時間 06:37、18:37 檢查。沒有持證人、施工時段及實測噪音資訊。點位及許可日期不代表實際施工。
- 正式同步以 environment 內的精簡快照作比較。首次不提示。日期、位置、識別碼或數量異常會隔離或沿用舊資料。歷史按到期月份分檔，未到期便消失的許可證暫不上圖。關注新證須另行啟用，僅以已儲存範圍計算。環境收藏及已讀記號保存在本機。
- 只有合約號碼或足夠長的工程全名與唯一發展紀錄相符才顯示關聯。保留每個文件編號。沒有官方證據時不判斷業權，供地年份分開計算。年期跨年度時按交集篩選。
- 取消公開資料權限時停用該來源並停止發布相關快照及衍生檔案，另行檢查歷史 Git 版本的處理。沒有使用 PDF、付費 API 或背景位置追蹤。

### 2D.7 底圖選擇與驗收

「圖層 → 底圖」中的自動模式維持第 14 級起使用 A。選 B 或 C 會在街道尺度（顯示級別四捨五入至 17 或以上）切換至向量圖，其餘尺度使用官方地形圖或簡圖。B、C 使用 [地政總署 Vector Map API](https://portal.csdi.gov.hk/csdi-webpage/apidoc/VectorMapAPI) 的原生第 15 級 WGS84 圖塊及本機地名，按畫面重繪建築、水體及道路，放大不會增加原始圖資。解碼或下載失敗時改用 A。C 額外疊加獨立的 OSM 路徑與鐵路，位置可能重疊，不能證明通行權。註明政府、CSDI、地政總署、OSM 來源及相關權利人，沿用上文的資料使用條款與 ODbL 資料下載方式。

2026-12-15 在昂船洲、朗天峰、中環站以相同的第 18 級視窗重播實測圖塊，每款每區三次。Chromium 390 × 700、DPR 2、CPU 4 倍降速、10 Mbps 及 70 ms 延遲。由已載入街道及地圖核心到可見底圖完成，中位數 A 881 ms、B 1178 ms、C 1171 ms。短距離平移的動畫回調中位數為 48、48、50 FPS。未包含官方即時網絡輪候，亦未使用實體手機。保留 A 作預設，B、C 按需使用。

瀏覽器只在切換向量圖時載入 site/vector.js。解碼器以 @mapbox/vector-tile 2.0.4、pbf 4.0.1、@mapbox/point-geometry 1.1.0 和 esbuild 0.25.6 產生。用以下入口打包為瀏覽器 ESM，保留檔頭三份授權及免責聲明。

```js
import Pbf from 'pbf'
import {VectorTile} from '@mapbox/vector-tile'
export function read(bytes){return new VectorTile(new Pbf(bytes))}
```
