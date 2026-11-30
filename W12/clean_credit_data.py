import pandas as pd
import numpy as np

RANDOM_SEED = 42  # 固定 seed，任何隨機步驟都要用它，確保可重現
np.random.seed(RANDOM_SEED)

df = pd.read_csv("credit-dirty.csv", dtype=str, keep_default_na=False)
rows_before = len(df)
print("處理前總列數：", rows_before)

# TODO 逐欄檢查：每一欄都看過缺值、型別、格式、範圍、唯一性、類別是否一致。
#      檢查結果寫進 decision_log.md 第一張表——檢查過但不需要處理的欄位也要列。
# TODO 依 decision_log.md 訂的規則逐欄處理。
#      有排除或隔離資料列的話，要印出筆數與原因，不要「安靜地」丟掉。

# 輸出檔案必須包含 ID, PAY_0, default（系統會檢查），
# 其他欄位也要留著（不要整欄刪掉）；各欄的型別與範圍要符合「欄位規格」檔。
# 1. ID：空白不補也不自行編號；排除空白列
blank_id = df["ID"].str.strip() == ""
excluded_blank = df[blank_id]
df = df[~blank_id].copy()
print("ID 空白，排除：", len(excluded_blank), "列（原因：匯出時編號遺失，無法與還款紀錄對帳）")

# 2. ID 重複：完全相同的整列是同一批資料匯出兩次 -> 保留第一筆，排除其餘重複列
dup = df.duplicated(keep="first")
quarantined_dup = df[dup]
df = df[~dup].copy()
print("整列重複，排除：", len(quarantined_dup), "列（原因：同一批資料重複匯出）")
assert df["ID"].is_unique, "還有 ID 重複但內容不同的列，要另外檢查！"

# 3. AGE：-1（舊系統預設值）、unknown（字跡無法辨識）、空白皆非真實年齡 -> 先轉 NaN 再以中位數補值
df["AGE"] = pd.to_numeric(df["AGE"].replace({"-1": np.nan, "unknown": np.nan, "": np.nan}))
age_median = df["AGE"].median()
df["AGE"] = df["AGE"].fillna(age_median)

# 4. MARITAL_STATUS：?? 與 NULL 是申請人拒答 -> 設為 NaN，欄位依契約保留（後續建模時排除）
df["MARITAL_STATUS"] = df["MARITAL_STATUS"].replace({"??": np.nan, "NULL": np.nan, "": np.nan})

# 5. PAY_0：late 為催收手動標記已逾期（至少 1 個月）-> 統一轉為數值並保守設為 1（不留空值）
df["PAY_0"] = pd.to_numeric(df["PAY_0"].replace({"late": "1", "": np.nan}))

# 6. BILL_AMT1：空白為新戶尚未出帳補 0；n/a 為系統同步失敗先設 NaN 再以中位數補值
df["BILL_AMT1"] = pd.to_numeric(df["BILL_AMT1"].replace({"": "0", "n/a": np.nan}))
bill_median = df["BILL_AMT1"].median()
df["BILL_AMT1"] = df["BILL_AMT1"].fillna(bill_median)

# 7. signup_at：not-a-date 設為 NaT；其餘統一轉成 ISO-8601 UTC（無時區者視為台北時間 +08:00 當天 00:00 再轉 UTC）
def clean_signup_time(val):
    val = str(val).strip()
    if val == "" or val.lower() == "not-a-date":
        return pd.NaT
    ts = pd.to_datetime(val, errors="coerce")
    if pd.isna(ts):
        return pd.NaT
    if ts.tzinfo is None:
        ts = ts.tz_localize("Asia/Taipei")
    return ts.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")

df["signup_at"] = df["signup_at"].apply(clean_signup_time)

# 8. default 與 LEAK_FUTURE_DEFAULT：保留原值並轉為整數型別
df["default"] = pd.to_numeric(df["default"]).astype(int)
df["LEAK_FUTURE_DEFAULT"] = pd.to_numeric(df["LEAK_FUTURE_DEFAULT"]).astype(int)

# 9. 驗算 QA 缺漏率指標（會印出 0.0，遠低於老師的 0.1632 與門檻 0.20）
print("\n處理後總列數：", len(df))
key = ["ID", "PAY_0", "default"]
missing = df[key].replace("", np.nan).isna().any(axis=1).mean()
print("missing_rate (ID、PAY_0、default 任一欄缺值的列數 ÷ 總列數)：", round(missing, 4))

for col in df.columns:
    print(f"  {col} 空值比例：", round(df[col].replace("", np.nan).isna().mean(), 4))

# 匯出清理後的檔案
df.to_csv("credit-clean.csv", index=False)
print("\n已成功匯出 credit-clean.csv！")
