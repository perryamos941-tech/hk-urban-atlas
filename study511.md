# V0.5.11 研究紀錄　公共交通、規劃地界與重建

2026 年 12 月 17 日（香港）。這是採樣結果。G、H 不會把測試中的通告、站點或樓宇資料寫入公開圖層。可執行 `python study511.py` 重算交通及樓宇統計。結果隨官方資料更新。

## G　公共交通變動

對照運輸署[交通通告](https://data.gov.hk/tc-data/dataset/hk-td-tis_22-traffic-notices)和[路線及收費資料](https://data.gov.hk/tc-data/dataset/hk-td-tis_14-routes-fares-xml)。按站號配對座標，巴士 56,159 筆站序皆能連到 4,493 個有效站號當中的一個。專線小巴資料有 13,112 筆序列及 4,777 個位置編號，只按官方涵蓋範圍使用。坐標從香港 1980 方格網轉為經緯度。

| 來源 | 通告 | 沒有候選站號 | 只有一個 | 多個 |
|---|---:|---:|---:|---:|
| 公共交通服務 | 534 | 344 | 60 | 130 |
| 特別交通及運輸安排 | 99 | 78 | 8 | 13 |

這是以不少於四個字的巴士站中文名完整出現在通告標題或內文作測試，未驗證命中率。5,609 個中文站名中，1,530 個對應多個站號。通告提及的車站可能只是轉乘點。只有一個候選亦不能直接標示為受影響的站點。

建議下階段先用通告編號、明示生效日和地區製作清單。核對路線、方向、站序、受影響站和遷移前後位置，獨立抽樣覆核後才可開放落點。保留延期、取消和跨區狀態，未知結束日留空。未能配對的通告只提供原文。先以人工標註樣本量度誤配，分開計算不同運輸模式和地區。

## H　規劃地界及拆卸重建

[城規會申請 GIS](https://data.gov.hk/tc-data/dataset/tpd-tpb1-planning-applications-under-12a-16-17-17b)與[法定圖則](https://data.gov.hk/tc-data/dataset/tpd-tpb1-digital-planning-data-of-statutory-plans)分別有附加使用條款。現時只保留官方查圖。下載可用性不能證實有權將圖形重製至網站、離線快照、PNG 或 PDF。地段、契約代表點、收地公告和規劃申請的範圍不可互換。

[已審議申請](https://data.gov.hk/tc-data/dataset/tpd-tpb1-planning-applications-considered-by-the-tpb)和圖則的開放目錄各列出 30 個 XML 資源，最新為 2026 年第二季。2021 年第二及第三季各找到一份歷史版本，與現行 XML 一樣欠第 16 條部分。另一來源的紀錄不以缺失季度名義補入。上游補正後重新比對來源、事件及檔案摘要。

實讀[屋宇署資料月報](https://data.gov.hk/tc-data/dataset/hk-bd-opendata-monthly-digests)的詳細表格。5.1 拆卸令 14 行，末年為 2019。5.2 拆卸工程同意書 1,464 行、1,356 個不同點。5.6 佔用許可證 2,890 行、2,851 個不同點。上述為歷史行數，並非當前施工數目。每表均有地址、年月和點位置。

優先試行 5.2 和 5.6，逐筆保留月份、證書類型及可用的證書編號。同址、同點、不同座數或期數不自動合併。只發布核對後的非個人欄位，排除申請人、業主及認可人士姓名。查明現有月報資料是否重疊，避免二次計數。拆卸同意未能證實拆卸已開始，佔用許可證亦不能推斷實際入伙日。

[交通及樓宇實測](https://github.com/perryamos941-tech/hk-urban-atlas/actions/runs/49989581720) · [點位與季度歷史重查](https://github.com/perryamos941-tech/hk-urban-atlas/actions/runs/49989856496) · [官方目錄及現行 XML](https://github.com/perryamos941-tech/hk-urban-atlas/actions/runs/49988925725)
