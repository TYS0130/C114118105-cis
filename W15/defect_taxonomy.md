## 缺陷分類 － 對應評分：defect_taxonomy
（把找到的問題歸成類別，不是只逐條列出；每一類都要說明為什麼該退件。）

| 你發現的問題 | 屬於哪一類 | 出現在哪裡（檔案／行為） | 為什麼這一類問題該讓專案被退件 |
|---|---|---|---|
| 特徵集納入 `LEAK_FUTURE_DEFAULT` | 資料洩漏（目標洩漏） | `credit_pipeline_v2.py`：`feature_cols` | 未來違約資訊在實際放款審查時不存在，會讓模型評估虛高、上線失效 |
| `StandardScaler.fit_transform(X)` 放在 `train_test_split` 之前 | 資料洩漏（前處理邊界錯誤） | `credit_pipeline_v2.py`：前處理與切分順序 | 測試集分布混入縮放參數，且樹模型不需要此步驟，會破壞驗證可信度 |
| 路徑寫死為本機桌面絕對路徑 | 環境與重現性（路徑依賴） | `credit_pipeline_v2.py`：`DATA_PATH = "C:/Users/pm/Desktop/credit-dirty_v2.csv"` | 換機器、換帳號或改目錄就會直接找不到檔案，無法重現結果 |
| 切分與森林模型未固定隨機種子 | 環境與重現性（隨機性未控管） | `credit_pipeline_v2.py`：`train_test_split`、`RandomForestClassifier` 缺 `random_state` | 每次重跑抽樣與切分都會變動，無法穩定重現也無法做公平版本比較 |
| 缺值與字串一律 `.fillna(0)`、空 ID 用 `!= ""` 過濾 | 資料品質與語意扭曲 | `credit_pipeline_v2.py`：`BILL_AMT1`、特徵矩陣、`df["ID"] != ""` | 把缺失／格式錯誤混同真實 0 元，且 `NaN` 形式的空 ID 擋不掉，會扭曲風險排序 |
| 未分層切分且僅看 `accuracy_score` 就宣稱可上線 | 驗證設計與上線治理失當 | `credit_pipeline_v2.py`：缺少 `stratify=y`、僅算 `accuracy_score` 並在註解宣稱可上線 | 信用違約常伴隨類別不平衡，缺少召回率、AUC 與完整驗證依據就放行會帶來授信風險 |

（逐一寫下你自己在缺陷範本裡實際找到的問題，不是背一份通用檢查清單；
找到幾項就寫幾列。）
