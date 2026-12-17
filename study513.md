# V0.5.13-F　當政府地理資料服務失敗時，有甚麼後備選擇？

2026 年 12 月 17 日，香港。這項研究以已發佈的 V0.5.12 資料及政府目錄為基準。測試只輸出統計，不得寫入地圖圖層、報告、歷史資料、通知或上次成功時間。

## 12 月 17 日實測更新

[下載檔逐筆比對結果](study513-static.md)涵蓋 GML 3.1.1 和 GeoJSON。兩者均有 2,037 個唯一證號，通過日期核對的 2,014 筆與 16:24 的 REST 補抓逐筆吻合。原始 GML 自報外框漏包 954 個點。按坐標逐筆核對才可使用。

另一次 [GitHub 測試](https://github.com/perryamos941-tech/hk-urban-atlas/actions/runs/50006006199/job/154143539250)成功取得 WFS 2.0 的 GML 3.2，一共 2,037 筆。與舊快照比較，2,014 筆有效紀錄均匹配，沒有類別或日期差異，也沒有相距超過 2 米的點。因當時主資料仍在沿用，結果只作參考。其後本機再測，取得服務說明的 GetCapabilities 請求逾時（curl 28）。兩次測試在不同時間及網絡進行，無法確定失敗原因。兩種 GML 結構須分開解析，兩個門檻分別是下載檔比較的 1 米及 WFS 研究的 2 米。

## 結論

首選保留上次完整資料及補抓失敗的來源。施工噪音可試用同一數據集的 WFS。即使更換格式，原站和備用查詢仍可能一起逾時。測試未證實有可全自動接替的獨立來源。

四個 [DATA.GOV.HK](https://data.gov.hk/tc/) 目錄的「下載」連結均指向 `portal.csdi.gov.hk` 的數據集頁。目錄列明的格式不能證明已取得該日檔案。以下部門網站只作核對，沒有自動擷取或重製其內容。

| 來源及規定更新周期 | 可交叉核對的政府渠道 | 應如何處理 |
|---|---|---|
| [施工噪音許可證](https://data.gov.hk/tc-data/dataset/hk-epd-rngteam-issued-construction-noise-permit) · 每日 · GML | [CSDI 環保署數據集](https://portal.csdi.gov.hk/csdi-webpage/dataset/epd_rcd_1664940858993_72368)及[環保署 EPIC 查證入口](https://www.epd.gov.hk/epd/epic/english/epichome.html) | 先驗證 WFS 與 REST 可比較的欄位。EPIC 可供查詢，尚未確認獨立批量下載及再發佈安排。 |
| [已簽立契約修訂](https://data.gov.hk/tc-data/dataset/hk-landsd-openmap-lao-lmc) · 公布後上載，最少每季 · GML | [地政總署交易紀錄](https://www.landsd.gov.hk/en/resources/land-info-stat/non-NTEH-land-transaction/lease-modification-transactions.html) | 註冊晚於簽立。按地段、簽立日期、註冊日期及用途逐筆核對，容許同地段多項紀錄。交易表不能推算地界。 |
| [加建隔音屏障](https://data.gov.hk/tc-data/dataset/hk-hyd-csdi-retrofitting-of-noise-barrier-projects) · 每季 · API | [路政署工程分期清單](https://www.hyd.gov.hk/en/our_projects/environment_protection/index.html) | 以工程編號、路段及階段比對。路名無法決定屏障的確實走線。與施工噪音許可證分開統計。 |
| [政府斜坡加固](https://data.gov.hk/tc-data/dataset/hk-cedd-csu-cedd-slope-contracts) · 每月 · API | [GEO 資料庫 FGDB](https://www.ginfo.cedd.gov.hk/geoopendata/eng/Slope_Contracts.aspx)及[香港斜坡安全網](https://hkss.cedd.gov.hk/hkss/en/prevention-of-landslide-hazards/landslip-prevention-and-mitigation-programme/slopes-under-or-pending-upgrading-works/index.html) | 有獨立域名下載入口。先核對格式條款、資料期、斜坡編號、合約及預計開工和完工季。未確認另一套獨立後台。 |

香港斜坡安全網 2026 年 12 月 1 日表列施工中 174 幅、待施工 256 幅，共 430 幅。12 月 17 日的本站快照有 438 個不同的斜坡編號，移除空格後仍是 438 個。兩者相差 8 個，尚不能斷定哪份資料有遺漏。[土力工程處欄位字典](https://www.ginfo.cedd.gov.hk/geoopendata/Data/Slope_Contracts/Slope_Contracts_Dict.pdf)用雙底線分隔前綴，本站 REST 來源用單底線。下一步宜先固定同一資料期，明列欄位對照再比編號和工程日期。

## 施工噪音 GML 試驗

[官方技術說明](https://portal.csdi.gov.hk/csdi-webpage/doc/GeoSpatialServices)列出 WFS、ArcGIS REST 及 WMS。WFS 可查詢要素，WMS 的地圖影像不能逐證驗算。[下載指引](https://portal.csdi.gov.hk/csdi-webpage/info/how-to-use-csdi-portal)列出 ZIP 下載途徑，各數據集可用格式仍須以個別頁面為準。

* `python pilot513.py` 執行離線測試。包括證號重複、無效日期、漏頁、欄位變動、座標軸倒轉、未知坐標系、壓縮檔結構及非必要欄位隔離。
* `python pilot513.py --probe dist` 只查環保署該數據集的 WFS。先取服務能力、欄位定義和預期總數，再嘗試一次完整 GML32 查詢，只要求證號、工程類別、簽發日、有效期及點位。單次最多 12 秒，整次最多 4 個請求。沒有備用網址輪詢。
* `python pilot513.py --archive /path/to/input.zip dist` 在本機比較官方下載的單一 GML 檔或 ZIP，來源檔應存於儲存庫以外。支援指定的 WFS 2.0／GML 3.2 成員結構，單檔上限 16 MB。其他結構、缺少坐標系、需要翻頁或未知總數的線上查詢暫停核對。若需翻頁，下一版須保證穩定排序及前後總數一致。
* `HOLD` 表示未能確認。即使數字吻合，若主資料沿用舊版或成功日期與今日不一致，亦保留此狀態。`MATCH selected_fields_only` 只代表該次比對的欄位符合試驗要求。診斷狀態與網站發佈的成功或失敗分開。

### 已實測甚麼

12 月 17 日保留快照記錄曾收到 2,037 筆，21 筆簽發日晚於生效日、2 筆簽發日尚未到，餘下 2,014 筆為 1,999 張一般建築工程及 15 張撞擊式打樁工程許可證。

以這 2,014 筆已整理的資料在記憶體內重組測試 GML32 壓縮檔，用相同的有效紀錄集合比對，全部證號吻合。再分別刪除一筆、更改一筆工程類別及移動另一點，正確找出缺少 1 筆、屬性不符 1 筆及偏移超過 2 米 1 筆。若用這份測試檔比對原始總量 2,037，因欠缺 23 筆隔離個案而未能通過。這項回放驗證了比對邏輯，不能證明政府 GML 的可用性或兩種來源實際一致。線上試驗結果另見當次驗收日誌的 `PILOT CNP` 一行。

### 建議開放條件

先保留雙軌核對至少 14 個香港日曆日，涵蓋一次有效期轉換。每日檢查同一資料期的總量、隔離原因分布、已接納證號集合、工程類別與日期。以大地線量度，試驗暫採 2 米作逐點覆核門檻，不能當作政府位置精度保證。另須比對中英文位置、跨區標記和地區，核實退證、過期、新收錄及重複通知的處理。模擬主服務中斷時，備用資料仍完整且可辨識發布日期，才考慮接入。無法核實時繼續沿用原快照並提示用家。

## 資料條款及限制

[DATA.GOV.HK 第 3 段](https://data.gov.hk/tc/terms-and-conditions)及 [CSDI 第 3 段](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC)列明在符合條件下可免費使用及複製，要求清楚標示來源和政府與相關機構的知識產權，並有彌償規定。地圖、分享圖片、PDF 和離線副本都應保留適用聲明。每個備用檔案仍需核對個別數據集的附加條款與格式要求。

尤其要查明[斜坡數據集的英文目錄](https://data.gov.hk/en-data/dataset/hk-cedd-csu-cedd-slope-contracts)列出的 [GEO 使用條款第 10 段](https://www.ginfo.cedd.gov.hk/GEOOpenData/Disclaimer_en.html)所指原有格式的限制，與 [GEO 資料庫下載頁第 8 段](https://www.ginfo.cedd.gov.hk/geoopendata/eng/Slope_Contracts.aspx)的署名及其他要求。兩頁措辭有異，建議就現有 CSDI 來源及備用 FGDB 分別核對。未釐清前，不把 FGDB 轉製或併入地圖與報告。

資料來源及知識產權歸屬包括香港特區政府、環境保護署、地政總署、路政署、土木工程拓展署土力工程處及相關機構。資料平台包括 DATA.GOV.HK、CSDI Portal 及 GEO Data Portal。本文為本站的技術評估。
