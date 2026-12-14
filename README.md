# HK Urban Atlas · 香港未來發展地圖

V0.3 Beta 2D.1-B.2 公開測試版。只提供已接入的政府工程及房屋資料。規劃及批圖不代表動工。工程配對、分類及設施辨識為本站推算。不同部門可分開記錄同一工程，數目為地圖項目數。資料不涵蓋全港工程、城規會申請、商場名單、預售及未定位鐵路計劃。簡化底圖及地名為 2026 年 12 月 14 日快照。

## 使用及部署

以 Python 3.12 執行 `python -m http.server 8000 -d site`，瀏覽 http://localhost:8000/ 。GitHub Pages 採用 GitHub Actions。推送 main 時驗證倉庫快照，手動或每日香港時間約 06:37 排程時重新下載及驗證。只有 site 目錄上線。排程不會把新資料寫回 Git，倉庫快照為初版基準。後續推送須先用最新資料重建，以免回退。

安裝 `python -m pip install -r requirements.txt`，執行 `python build.py` 及 `python verify.py`。下載失敗、資料大幅減少、出現未知欄位於成品或必要署名缺失時停止部署。若授權失效，先在 Pages 取消發布，再把 registry.json 的對應項目設為 SUSPENDED，重建及驗證後才恢復。歷史 Git、舊下載或第三方快取不會自動刪除。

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
© Map from Lands Department · 香港特別行政區政府地政總署 · CSDI [地形圖](https://portal.csdi.gov.hk/csdi-webpage/apidoc/TopographicMapAPI)及[繁體中文標籤](https://portal.csdi.gov.hk/csdi-webpage/apidoc/MapLabelAPI)。自動模式於第 14 級起顯示，亦可選擇詳細模式（第 10 至 20 級）或簡圖。圖塊按視窗直接向官方服務請求，不打包或批量下載。標籤及建築輪廓由官方提供，並非測量或通行權證明。若載入失敗可按重試。搜尋詞不傳送給地圖服務，但服務會收到 IP 及可視範圍的圖塊編號。
