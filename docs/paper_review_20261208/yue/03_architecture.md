# 3. 第一次選擇之前嘅架構

## 3.1 決定性嘅界線

論點 C06. 下游模型評估唔到一個從來冇去到佢輸入嘅結構。呢個係數據流嘅限制，並唔係子進程 (subprocess) 本身固有嘅限制。子進程可以讀到正確嘅共享表；進程內 (in-process) 嘅代碼仍然可能太遲先綁定。喺檢查過嘅決賽方案構建器 (finalist builder) 入面，喺將 e5_dump.parquet 綁定到 CTX 之前，階段 5 就已經呼叫 casmi_final.main()。呢個次序並唔能夠確立候選結構係喺第一個截斷點 (cutoff) 之前已經構建好。

預期嘅設計係喺目錄選擇開始之前，開啟一個候選登記冊 (candidate registry)。譜庫檢索、類似物搜尋、虛擬轉化同 M7 都會將結構插入落去。每個關係都保留原始 SMILES、完整結構分子身份、度量組 (metric group)、來源、可能嘅母體結構同生成操作。之後先係計算特徵同一個凍結咗嘅選擇政策。喺已標籤數據上，量度每個截斷點前後嘅正確答案保留率 (truth retention)。

## 3.2 必需嘅評分器同缺失值

論點 C07. 當權重、必需特徵或者所要求嘅預測唔可用嘅時候，必需嘅模型必須停止。分數表用 molecule_id 同 structure_id；重複嘅鍵、未知嘅結構同無法解釋嘅缺失行，都係違反合約。避免喺冇版本檢查嘅情況下，用 glob 優先嘅方式選擇檔案。manifest 要記錄實際使用咗嘅位元組，包括大檔案。一個截短到 500 個檔案名稱嘅清單，並唔提供完整譜系。

如果排名模型係針對嗰個條件訓練嘅，而且獲得明確嘅可得性遮罩 (availability mask)，可選通道就可以缺席。呢個同已量度嘅零分唔同。通用嘅 nan_to_num 會掩蓋呢個分別。因此，目前容許將一小部分缺失嘅 panel 特徵填零嘅做法，唔符合預期嘅強制性合約。

鄰居網絡必須讀取實際嘅 ms2_mzs 同 ms2_normalized_intensities 欄。對未知欄名使用空預設值，可能會悄悄噉停用一個模組。移除同一個分子嘅質譜之間嘅自我邊 (self-edges)，並限制相關鄰居嘅貢獻。要將 test-test 傳播標示為轉導式推論 (transductive inference)，並檢查適用嘅比賽條件。

## 3.3 兩個層次同正確嘅匯出

喺每個度量組之內，完整結構仍然可以獨立評分。用可得嘅結構證據揀選一個代表，並記錄未解決嘅立體化學。然後為最多 25 個名額排列度量組嘅名次。較大嘅組唔會單單因為包含較多立體異構體，就自動獲得額外嘅票數。

匯出要跟足 sample_submission.csv 入面 molecule_id 嘅確切次序。一個分子有多張質譜，都只產生一行。缺失或者多出嘅 ID、無效 SMILES 同重複嘅度量鍵都係錯誤。AST 解析成功只係確立語法：JSON 記號 true 同 false 係有效嘅 Python 名稱，但如果未定義，就會引致 NameError。因此，亦都要喺乾淨嘅 Python 進程入面執行生成嘅配置。

## 3.4 排名之前先連接 (join) 分數

重播喺舊有 panel 入面，按 `(_group, cand_key)` 連接每個分數。`validate="1:1"` 可以捉到重複嘅候選行，而 null 檢查就揭露缺失嘅必需分數。v1 遷移按候選嘅分子身份評分，明確噉聚合各次採集，並保留 `structure_id`，直至揀定確切嘅結構為止。草稿喺最終排名之前，用 M9 top-100 嘅構建方式。草稿匯出器將查詢 ID 排序，並且按每個度量鍵揀第一個已登記嘅 SMILES。確切嘅樣本 ID、輸出次序同最受支持嘅完整變體，需要獨立嘅端到端檢查。

```python
    panel = panel.join(ranks, on=pair, how="left", validate="1:1")
    if panel["s_E1U"].null_count():
        raise ValueError("Stored meta-ranker does not cover the paired replay pool")
```

[候選構建同矩陣](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2511) · [查詢聚合](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L183-L226) · [配對重播代碼](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/collect_cases.py#L140-L151) · [草稿匯出同證據](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/pull/140) · [匯出合約](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2698-L2733)
