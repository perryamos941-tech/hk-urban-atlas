# V0.5.7-D　地段參考層研究

2026 年 12 月 16 日。此測試只讀取已發佈的文字線索，另以模擬畫面及自製 GML 樣本測試。沒有向地政總署地圖 API 發出請求，沒有把申請連到任何坐標、公開地段圖形或改動主地圖。

## 70 宗候選再排除 4 宗

以 V0.5.6 發佈版本 `7f99a19` 重播。截至 2026 年第二季的 6,321 宗申請，按以下次序篩選。

| 條件 | 剩餘宗數 |
|---|---:|
| 中英文完整指向單一地段編號 | 568 |
| 有推算行政區 | 564 |
| 完整地段編號沒有與其他申請共用，地址沒有部分用地、政府土地、多個地段等提示 | 295 |
| 末次審議在最近八個收錄季度內，屬第 16 條的批准類結果 | 70 |
| 連其他申請的部分配對等別名亦不重複 | 66 |

原先的 70 宗中，57 宗是臨時批准類結果。只看審議日期無法推斷目前有效或已動工。核心用途有 12 宗，沒有安老類樣本。

額外四宗涉及北區兩宗、元朗及屯門各一宗。其完整地段編號同時出現在其他申請的部分地段描述。兩宗申請可以合法涉及同一地段，這項檢查只縮窄首輪測試範圍。剩餘 66 宗分布於元朗 25、北區 18、屯門 7、大埔 6、九龍城 3、離島 2、荃灣 2、西貢 2、南區 1。全部有待實地段資料及版本核對。恆香附近的兩宗申請涉及部分地段或政府土地，不能以完整地段代替申請範圍。

## 實際畫面大小決定能否查詢

[地段搜尋 API](https://portal.csdi.gov.hk/csdi-webpage/apidoc/LPPUNSearchAPI) 可按地段號碼或 Lot CSUID 找位置。[地段索引 API](https://portal.csdi.gov.hk/csdi-webpage/apidoc/LotIndexAPI) 按香港 1980 方格網傳回 GML。畫面地面寬度和高度分別不得超過 750 米及 600 米。私人地段、政府撥地及短期租約是不同類別，不能據此推斷涵蓋全部政府土地。

| 模擬畫面（CSS 像素） | 縮放 | 換算地面寬 × 高（米） | 符合視窗限制 |
|---|---:|---:|---|
| 390 × 844 | 17 | 432 × 928 | 否 |
| 390 × 844 | 18 | 216 × 465 | 是 |
| 1,360 × 844 | 18 | 752 × 465 | 否 |
| 1,360 × 844 | 19 | 376 × 233 | 是 |

在元朗一帶以 Web Mercator 256 像素圖磚模擬，每條邊取樣 201 點，以 pyproj 轉為 EPSG:2326，再將外框向外取整。此為視窗估算，正式查詢必須重算當時整個顯示範圍。不能分割大畫面規避限制。應由用家選擇查看，放大至合規才查詢，移動或轉向後捨棄舊回應。保留官方標誌及 © Map from Lands Department，限制短時間請求數量。兩項 API 均公布舊域名將於 2027 年 3 月 15 日停用，應沿用新域名 `mapapi.hkmapservice.gov.hk`。

## 另一條更新途徑

[數碼土地界線圖 iC1000](https://data.gov.hk/tc-data/dataset/hk-landsd-openmap-development-hkms-digital-c1k) 目錄列明每兩星期更新，另有[逐個地圖方格更新日期 CSV](https://data.gov.hk/tc-data/dataset/hk-landsd-openmap-revision-date-of-digital-land-boundary-maps-ic1000/resource/883023e1-5610-4a40-b8d5-53cdf61de7fb)。可先檢查日期表，標記需要重查的方格，再核對[季度地段資料](https://data.gov.hk/tc-data/dataset/hk-landsd-openmap-landsd-lot)的地段分割、合併及識別碼。跨方格須整體覆核。日期前移、缺項或來源失效時先保留待核提示，不能憑方格更新日期認定某宗申請已改界。

[地政總署地段索引圖說明](https://www.landsd.gov.hk/tc/survey-mapping/mapping/land-boundary-map-plan-production/lot-index-plan.html) 指出界線只供識別，更新可以滯後。[CSDI 一般條款](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC)及[署名指引](https://portal.csdi.gov.hk/csdi-webpage/info/FAQ)涵蓋附條件的免費使用，須標明來源及權利人，並有彌償責任。不同下載檔、地圖服務和申請 GIS 的適用條款仍須分開核實。此路線只用作地段參考，沒有據此開放申請地界、計距、離線或圖像匯出。

## 測試範圍

安裝專案依賴後執行 `python lotpilot57_test.py dist`。以 `python lotpilot57.py dist` 輸出匯總。對發佈檔案逐一檢查 SHA-256，八季窗口隨資料季度推移。測試只對相同輸入套用舊版總數。

GML 採用虛構資料結構，只接受簡單矩形。測試包含缺項、重複、過期、錯區、畫面已轉換、坐標系統不符、外框截斷及不支援的內洞。尚未檢查官方實際欄位、複合圖形、跨域載入、服務可用性及實機效能。正式接駁前應以准許使用的樣本確認這些條件，無法確定時僅保留文字。

政府資料及相關知識產權歸香港特別行政區政府、地政總署、城市規劃委員會及有關機構。資料來源包括 DATA.GOV.HK 及 [Common Spatial Data Infrastructure (CSDI) Portal](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC)。
