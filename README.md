# HK Urban Atlas · 香港未來發展地圖

## V0.5.4 · 地圖上的地名相關規劃

放大地圖至社區（縮放級別 13 或以上），或搜尋地標並點選地點。下方的「地名相關規劃」會隨地圖移動。點地名和用途，再選申請編號，便可查看歷次決定、複製編號或到城規會查核。「全部」可按地名、用途、末次決定、日期及小型屋宇篩選。可收起提示，或在「圖層」關閉。另開「參考地標」後，縮小地圖可看分區申請數。

- **地名與地盤**　瀏覽器從 OpenStreetMap 地名索引選取畫面中心 1 公里內的地名和街名，在已收錄的審議地址中，優先比對完整長名稱並核對推算地區。跨區、同名及只列地段的地址可能誤配或漏配。每個清單按申請編號去重。1 公里只用於挑選地名。地名提示不會為申請建立坐標、合併同區個案，亦不會增加附近發展數目或分享圖中的工程。歷史申請未必仍有效。
- **排列與更新**　安老、學校及醫療優先列出相關申請最多的地名，同數選最近。住宅和商場選最近的相關地名。各區共用規則，例子只在測試檔內。全港視圖毋須預載申請。每次新版本載入時用當期規劃及地名快照重新建立索引。季度資料缺漏沿用原有提示。已儲存的離線快照可在「更多」重新儲存。
- **A　官方來源**　[城規會資料目錄](https://data.gov.hk/tc-data/dataset/tpd-tpb1-planning-applications-under-12a-16-17-17b)要求遵守下載檔內專用條款。每日發展同步由 sources54.py 核對目錄提示摘要、服務、四個圖層名稱、型別、坐標系統及必要欄位。例行異常會在 Actions 提示，另可用 --strict 嚴格檢查。這項檢查不下載地界，也不自動確認包內條款。inventory54.json 保存本次 ZIP 校驗值、內檔名稱、內檔日期（非公佈日期）及各項使用權狀態。原樣展示、轉換、圖磚、代表點、計距、匯出、離線及分享均待核，未開放任何申請地界功能。若日後核實權限，仍須釐清各項用途的署名安排及相應驗收要求。
- **B　驗收**　用 python names54_test.py dist 比對十八區索引。python browser54.py 測試地標、移圖、窄屏及篩選。version53_test.py 及 livecheck.py 使用同一流程核對離線與正式站的地名提示、申請詳情及資料狀態。
- **C　獨立試驗**　python trial54_test.py 以合成樣本檢查延期、覆核、重複、圖層轉移及季度重播。已持有相同資料的本機可用 python trial54.py --baseline --planning dist/planning.json --past OLD --current NEW 重播封存組合。只解讀非空間屬性，逐宗比對編號、條文、末次日期和結果，只輸出統計。試驗不接入網站，不解析申請附件，不核實地界、施工或許可有效性。

## V0.5.3 · 地段與門牌搜尋

- 在全港規劃搜尋輸入地段（例如「DD 124 LOT 1169 RP」、「IL 8945」）或中英文街名連門牌。選「地段已配對」、「單一門牌參考」或「有相同地段或門牌的其他申請」縮窄結果。共用地段或同區門牌的紀錄可互相查閱，仍各自保留原申請編號及決定。
- 地段核對採用地政總署五份非空間資料表及城規會季度中英文 XML。地址核對採用地址搜尋服務及分區資料。原文提到部分地段、分割、合併、街號範圍或有歧義時，會另行標明。文字相符和位置核實分開處理。配對資料不含地界、坐標、業權人或單位資料，不會加入附近工程數目。
- 每日更新流程執行 python evidence53.py。規劃紀錄有變動或相隔 30 日會重新配對，地址檔有變亦會重算門牌。個別來源失敗會保留上次通過檢查、申請內容仍相符的配對，顯示回退狀態並在下次重試。手動執行主流程會要求更新。來源及使用條款見「更多 → 資料日期及覆蓋」、sources52.json 及 evidence53.json。
- 網站版號由 version53.py 統一提供。頁首及「更多」上、下兩處均顯示同一版本，資料檢查時間與街道資料日期另列。建置後以 python evidence53_test.py --fresh、python browser53.py、python version53_test.py 核對配對內容、窄螢幕搜尋、離線快照及版號。正式網站另由 livecheck.py 驗證。

## V0.5.2 · 全港規劃搜尋及自動更新

- 用「地名＋用途」或申請編號找已審議個案，例如「大旗嶺 安老院」、「十八鄉路 住宅」。可切換十八區、隱藏小型屋宇、查看未定位個案及關注新決定。搜尋工廠俗稱得到的是地標。選擇地標後可經附近地名查閱全港申請，無地界證據的結果不計入附近數字。
- 沒有任何申請專用的別名、座標、地盤連結或圖則批核判斷。兩宗舊例僅作回歸驗收。未有地圖標記不等於沒有申請。
- 每日核對兩份 DATA.GOV.HK 季度 XML 目錄。新季度須已完結、在連續目錄中、網址和資源身份正確、下載及完整性檢查成功。已確認清單見 [tpb_catalog53.json](tpb_catalog53.json)。首次核對截至 2026 Q2。暫緩展示 2026 Q3 及兩季缺少 XML 佐證的舊補錄。保留來源快照和裝置關注。未完成審議的申請可能尚未收錄。
- 公營房屋用地在位置和名稱證據唯一且相符時沿用現有識別碼。地址搜尋服務按週檢查，供應方按月更新。屋苑及工廠地標只用作搜尋。地圖資料異常時保留上次通過檢查的快照。
- 網站「更多 → 資料日期及覆蓋」可查各來源及授權連結。獨立 JSON 副本及分享圖附來源。分段掘路檔案及北都範圍使用 items，區界使用 zones。原始來源檔案結構保持不變。
- 分支測試使用 review52.yml。可另行執行 python research53xml.py 核對已列入目錄的 XML，及 python research53bc.py dist 重算文字線索。research53full.py 接受官方地址 ZIP 及 dist 目錄，僅輸出彙總。研究工具不會在網站執行。

## 參考地標與驗收範圍

本版公開已驗收的搜尋、摘要、地名線索、離線及資料保護功能。搜尋結果會分開顯示主要發展項目、歷史申請和地名線索。後兩類不加入工程總數。切換「近期影響」開啟道路、封線及噪音許可證篩選。「深入研究」開啟申請及圖則。附近摘要支援 500 米及 1、3、5 公里。規劃關注記錄可隨主收藏手動備份及還原。分享地圖時須獨立同意才會附加搜尋字詞。圖片 QR 只還原中心及半徑。

- 「更多」可查資料期、最近核對及回退狀態。首度記錄內容版本的日期不等於政府發布日期。屋宇署資料以月報期計算距上次事件的月份。24 個月及以上提示待核，36 個月及以上在附近摘要後列。分期、單位數、入伙紙編號及距離需與全組事件一致。歧義個案保留待核。
- 「儲存離線快照」按檔案摘要檢查及保存本版公開程式、輕量底圖、主要發展及規劃搜尋。瀏覽器可回收快取。第三方圖磚、即時許可證、動態鐵路等仍需網絡。離線時不會把位置連結存作首頁。
- 地名來自獨立 localities5.json，© OpenStreetMap contributors，Geofabrik HK，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。附近地名只用於搜尋地址原文，同名或重疊可能造成多個結果。不可據此計算地盤距離。未加入官方地段衍生坐標、城規會 GIS 圖形或 PDF。
- 建置環境為 Python 3.12、requirements.txt、Playwright 及 Chromium。以乾淨 dist 執行 python pack.py，再執行 python planning_test.py、python rc_gate.py、python audit04.py、python release04.py、python rc_browser.py、python planning_browser.py 和 python area_test.py。rc5.yml 不會部署。
- 公開測試版以 python rc_gate.py --reference-only 驗證規劃資料只含文字紀錄及獨立地標。日後若要開啟地盤定位，須先通過 python rc_gate.py --public。現有規劃資料只有參考地標，沒有工程級位置。尚未有獲確認可公開的地盤圖層及獨立審核。須先完成定位來源條款核對，提供 18 區至少 2,000 宗獨立樣本、相關申請可靠定位覆蓋率至少 85%、高可信位置準確率至少 98%、合併準確率至少 99%、已落成仍標示施工比例不超過 1% 的證據，再由建置程序計算 independentAudit。舊校準樣本及地區分類數字不可代替。合併前亦需重新核對公開站測試條件。
## V0.4.4 · 城規會申請及法定圖則

選「圖層 → 規劃申請及改劃」查閱季度決定。關注儲存於本機，可在規劃清單按「我的關注」查看新決定。

- 香港特別行政區政府、城市規劃委員會及屋宇署等擁有相關政府資料的知識產權。依 [DATA.GOV.HK 使用條款](https://data.gov.hk/tc/terms-and-conditions) 整理[規劃申請](https://data.gov.hk/tc-data/dataset/tpd-tpb1-planning-applications-considered-by-the-tpb)、法定圖則公告及[屋宇署月報](https://data.gov.hk/tc-data/dataset/hk-bd-opendata-monthly-digests)。本站獨立整理，非政府認可。每宗附來源，未使用 PDF、新聞全文及城規會 GIS 圖形。
- 2019 年第一季起按申請編號合併第 12A、16、17 條已審議事件。2021 年第二及第三季第 16 條補錄暫不公開。每日檢查最近已收錄季度及後續已完結季度 XML，失敗保留舊資料並重試。未審議個案、較早季度事後修訂及不同編號的後續申請未必能追蹤。圖則按圖號列出，沒有憑同區推定改劃獲批。
- 地區與用途由本站推算。兩年前的許可及臨時批准列作待核實，沒有推定失效日期。屋宇署批圖、同意施工、動工、佔用許可證只作相同門牌資料，沒有據此判定同一工程。歷史申請獨立於發展總數及分享圖。
- [獨立地標資料庫](https://perryamos941-tech.github.io/hk-urban-atlas/plan-points.json) 及 plan-osm.json © OpenStreetMap contributors，經 Geofabrik 提供，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 分享。每週核對，位置只供辨認地標。低縮放時只顯示部分地區摘要以免遮擋。未定位個案可搜尋，不參與距離計算。
- 在乾淨工作目錄執行 `python pack.py && python planning_test.py && python audit04.py && python release04.py`。另備 Playwright 及 Chromium 後可執行 `python planning_browser.py`。

## V0.4.3 · 住宅入伙紙核對

每日同步以屋宇署《資料月報》表 5.6 核對施工參考。只篩查 2023 年起、至少 10 伙、具可識別 OP 編號的住宅紀錄。入伙紙位置須嚴格落在小於約 1.5 公頃的圖形內。另以門牌街名完全吻合、座標在同一地盤內的座數位置，核對被地盤完全包含的樓宇。只隱藏有衝突的社群圖形，不能推論整個屋苑或分期發展均已落成。沒有按距離清空附近工程。其餘圖形仍有滯後風險。

[屋宇署月報](https://data.gov.hk/tc-data/dataset/hk-bd-opendata-monthly-digests)及地址搜尋服務的資料權利屬香港特區政府、屋宇署、數字政策辦公室及相關機構。核對結果只保留 OSM 識別碼和快照校驗資料。獨立 OSM 原始摘錄留在儲存庫，公開地圖按核對結果篩選，沒有匯出政府地址或入伙紙坐標。來源異常時保留上次已核對版本，未核對的新幾何不能取代舊版。

## V0.4.2 · 地區研究及施工參考

「地區發展摘要」可切換規劃、獲批及施工。獲批不代表動工，預測不代表承諾，缺失或其他狀態可能未列在三組內。各數字按現有篩選計算。

「圖層 → 工程及環境 → 施工參考」預設關閉。數字代表圖形數，同一工程可能含多個圖形。點擊數字放大，再選取範圍查看 OpenStreetMap 原始紀錄。未核實標記不參與項目統計、附近半徑、日期篩選或分享圖。未新增推算地段坐標或改繪規劃界線。

[施工圖形資料庫](https://perryamos941-tech.github.io/hk-urban-atlas/construction.json) © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，來自 Geofabrik 香港摘錄，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。features 每列依次為 OSM 編號（w 道路或封閉線、r 關係）、類別旗標（1 在建樓宇、2 施工用地、3 兩者）、WGS84 經緯度 MultiPolygon 坐標。date 為來源快照日期。每週隨街道流程驗證日期、完整性及圖形，失敗時沿用已驗證版本。發布前執行 python pack.py、python release04.py 及 python footprint_test.py。


V0.3 Beta 2D.12 公開測試版。提供已接入的政府工程、房屋及未來鐵路資料。規劃及批圖不代表動工。工程配對、分類及設施辨識為本站推算。不同部門可分開記錄同一工程，數目為地圖項目數。資料不涵蓋全港工程、城規會申請、商場名單及預售。簡化底圖及地名為 2026 年 12 月 14 日快照。

## 2D.12 未來鐵路

- A　首批收錄 18 個項目或分期，12 個有參考位置。依路政署及政府公報整理，逐項附來源。研究項目預設隱藏。竣工、結構工程及投入服務年份分開列明。鐵路不加入一般發展項目總數。
- B　圖層 → 未來鐵路 → 路線及車站。可直接搜尋凹頭站，查看附近 1 公里工程、分享及本機收藏。距離為直線估算，附近工程不表示隸屬該鐵路。
- C　每三小時排程檢查[政府新聞公報](https://www.info.gov.hk/gia/rss/general_zh.xml)，時間按香港時間 00:37 起計。只處理可辨認的標題，按公報網址去重，保留歷史。新項目需符合命名和事件規則，遇多線、分段、預告及不確定日期保守處理。RSS 有限，錯過的公報、正文及 PDF 未必涵蓋。每週跟隨道路資料更新 OSM，未確認位置不畫線。來源異常沿用上次快照。每日另查公開資料雜湊及時效，異常會在 GitHub Actions 標示，排程依賴 GitHub 運作。
- [OSM 參考幾何下載](https://perryamos941-tech.github.io/hk-urban-atlas/rail-osm.json) 由 Geofabrik 香港摘錄整理，© OpenStreetMap contributors，[ODbL 1.0](https://www.openstreetmap.org/copyright)。位置、站名及走線可不完整，並非政府定線。公報資料權利屬香港特別行政區政府及相關機構。
- 測試可執行 `python rail_checks.py`。打包後執行 `python rail_test.py` 測試瀏覽器，部署後以 `python rail_health.py` 核對公開檔案。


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

### 2D.8 街道、搜尋及自動更新

- 繼續使用 Leaflet 和 Canvas。自動模式保留政府地形圖。選取「清晰向量圖」或「混合街道圖」並放大至第 17 級後，可見沿道路繪製的名稱。混合模式另繪 OSM 路徑及鐵路。橋、隧道和繪圖次序依賴來源標記，線條不表示公眾通行權。個別樓座位置依照地址資料估算。
- 全港概覽保留原有 site/osm.json。第 15 級起，獨立街道圖層按畫面範圍載入 0.025 度網格。行動裝置可在「更多」查閱街道及地名資料日期。「關於」提供完整 ODbL 衍生資料庫。網站不批量下載政府圖磚。
- 在香港星期一早上的排程（UTC 星期日 22 時 37 分）、首次缺檔或手動執行 Pages 流程時，嘗試從 [Geofabrik 香港](https://download.geofabrik.de/asia/china/hong-kong.html) 取得新資料。MD5 無變化時略過重建。核對時間、香港座標範圍、資料量及 10% 下降門檻。核對通過才原子替換 mobility.json。下載或轉換失敗時沿用最近快照，工程及環保署同步繼續執行。
- 街道及地名資料庫為 © OpenStreetMap contributors，依 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。原始下載與衍生資料並無政府背書。官方資料和 OSM 分開發佈。
- CNP 先排除無效時段，再分別統計檢查日後簽發和晚於生效日期簽發，兩類互斥。繼續隔離，避免把異常資料列為有效許可證。
- 在乾淨工作目錄執行 `python verify.py`、`python journal_test.py`、`python pack.py`、`python environment_test.py`、`python acceptance.py` 和 `python map_test.py`。最後一項需要已驗證的 mobility.json、Playwright 及 Chrome，使用真實本地路網及合成政府圖磚，涵蓋十區三款底圖各三次、100 個搜尋詞及 1,020 次縮放。搜尋比較首三個顯示名稱，不能單憑結果判斷座標精度。

#### 驗收記錄

昂船洲、朗天峰及中環站第 18 級。Chromium 手機模擬 390 × 700，DPR 2，CPU 四倍降速，10 Mbps，延遲 70 ms。使用抽樣政府圖磚本地重播，沒有量度 S25 Ultra 真機或香港流動網絡。九次冷啟動從導覽到移除載入提示的中位數 1.775 秒，到政府底圖及當區路網就緒的中位數 2.540 秒。上一版同口徑為 1.893 秒及 4.118 秒。各地點與模式僅一次冷啟動，不能保證服務回應時間。

另於網站核心、概覽路網與搜尋資料就緒後，切換底圖並移至指定地點。三區每款三次共 27 次。A、B、C 的詳細底圖完成時間中位數依次為 794、1,537、1,570 毫秒，短距離平移動畫的回調率中位數約為 46、44、47 FPS。此操作在 2D.8 會同時請求當區網格。向量模式比原先慢，未達 800 毫秒及 55 FPS 的優化目標，保留 A 作預設。

100 個搜尋詞有 98 個首三項精確命中。太古城中心與形點只找到各期，未當作精確命中。12 月 15 日核對 2,025 筆 CNP，其中 20 筆在開始日後簽發、2 筆簽發日尚未到，沒有假定異常原因。個別來源的數量及分類會隨同步改變。

同區先載入街道，再以 A、B、C 順序反覆切換，容許瀏覽器及向量快取重用。三區各三輪共 27 次，中位數分別為 564、349、263 毫秒。C 在 B 之後會受惠於同一向量快取，未必代表其他切換順序。

## Beta 2D.9 · 道路及維修

- 「圖層」內開啟「道路及維修」。分開查看掘路准許證、主要道路封線及臨時封路通告。通告只列原文連結及搜尋結果。准許證有效期不代表正在施工，鄰近噪音許可證亦不代表屬於同一工程。
- [路政署掘路資料](https://portal.csdi.gov.hk/server/rest/services/common/hyd_rcd_1629267205230_65124/MapServer/) 每逢星期五嘗試更新，失敗後重試。分頁核對圖形編號，以證號統計，分段保留個別工期和用途。首次快照作比較基準。分類按文字推斷。
- [運輸署臨時封路通告](https://www.td.gov.hk/datagovhk_tis/traffic-notices/Notices_on_Temporary_Road_Closure.xml) 預定香港時間每日 00、06、12、18 時的第 37 分同步，排程可能延遲。同步失敗保留舊快照。主要道路封線在用家開啟圖層時另外讀取，涵蓋範圍有限。
- 底圖繼續使用 Leaflet 及 Canvas。分級切割路網，另行載入區域索引和可見範圍圖形。以 python works.py 同步，python pack.py 打包，再以 python works_test.py、python acceptance.py 及 python map_test.py 測試。需要 Playwright 和 Chrome 或 Chromium。

## Beta 2D.12 · 圖層及工程查詢

- 點選「圖層」直接切換城市發展、道路及環境資料。部分開啟以減號表示。「個別發展類別」保留詳細選項。只有已收錄的發展類別才有開關。
- 「篩選」可選地區、工期、發展階段和資料變更。先開啟「道路維修」再選多個工程類別。「底圖」提供風格示意圖、着色、標籤密度、填色及畫質控制。
- 點選工程名稱、範圍或鄰近位置開啟資訊卡。拖曳卡頂或用箭嘴切換高度。准許期及附近封線均不代表實際施工。工程用途按官方原文整理，其他說明為一般性提示。
- 道路關注只存於本機瀏覽器，與發展項目收藏分開。分享連結只含准許證編號，未包含個人定位或指定分段。若最新快照不再收錄該證，會提示未找到。
- 打包時將根目錄 deck.js 和 deck.css 併入版本化檔案。沿用原有資料及同步。執行 python deck_test.py 測試手機、窄屏、桌面、觸控、關注及分享。此測試使用 2026 年 12 月的驗收樣本。

## 2D.12　地區發展摘要

在搜尋結果按「1 km 內」即可查看摘要。選取地點後亦可在地圖改半徑，或以「搜尋此畫面」轉用畫面範圍。按目前篩選及項目識別碼計數，聚合數字代表組內項目，多位置工程可跨組。許可證、環評及鐵路另列。直線距離按已知圖形計算，代表點不表示完整工地。時間篩選按年份區間相交，供地與落成分開標示。變更依本站日誌及目前可見項目統計。

- 保留原始 pid、來源、收藏和分享格式。追蹤資訊在讀取時從來源檢查日期和歷史事件計算。未證實同一項目的紀錄分開處理。城規會資料維持隔離，未新增未核准來源。
- [政府資料歷史 API](https://data.gov.hk/en/help/api-spec) 每日檢查七日內的快照，每週或偵測缺口時檢查三十日。由鐵路收錄基準起算，缺失日期重試。每日快照不保證涵蓋全部公報。只有同一對象在標題和內文均有明確通車證據且原已進入建造階段才自動標記通車。保留相關消息及未確認紀錄。
- 三小時中段檢查如資料無實質變動且上次發佈檢查仍新，略過重新打包。每日獨立核對公開主資料、道路、環境及鐵路的完整性及時效。排程並無服務保證。
- 使用 Python 3.12 及 requirements.txt。執行 python rail_checks.py、python verify.py、python journal_test.py，在空白 dist 執行 python pack.py。安裝 Playwright 及 Chrome，再執行 area_test.py、district_test.py、map_test.py、acceptance.py、deck_test.py、rail_test.py。測試分支僅有讀取權限。
