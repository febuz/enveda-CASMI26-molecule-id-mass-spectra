# 2. 數據模型、溯源同知識來源

## 2.1 合約同已完成嘅遷移

論點 C04. Arrow 或者 Polars schema 唔能夠確立每個產生者 (producer) 都已經遷移。較早前嘅合約測試驗證咗一個樣本組合 (sample bundle)；完整遷移同聯合生產嘅證據仍然係獨立嘅任務。同樣道理，匯入一個 ZeroPandas 守門檢查 (guard)，並唔能夠確立所有依賴喺乾淨嘅 kernel 入面都運作到。要區分設計、原始碼實作、功能性 fixture，同完整運行入面嘅實際活動。

物理模型定義咗 64 個表，合共 524 個 Arrow 欄。`spectra_clean` 嘅主鍵係 `(spectrum_id, preprocess_id)`。每個查詢有自己嘅 `query_id`，並且保留 `competition_molecule_id`。內部嘅 `molecule_id` 描述一個以保守方式定義嘅化學實體。`chemical_structure` 保留完整嘅圖，包括來源 SMILES 同異構 SMILES、CXSMILES、立體組 (stereo groups) 同電荷。度量欄位仍然係一個獨立推導出嚟嘅欄位。Kaggle CPU 合約 v2 入面嘅 15 項檢查，用 fixture 覆蓋物理規格。兩部機器同所有產生者都需要各自嘅遷移證據。

物理套件 M1、M2、M3 同 M4 載有質譜、結構、分子指紋同分類體系 (taxonomy)。M5 同 M6 分別係 UltraMS 同 DreaMS。佢哋嘅 Parquet 索引將 `(spectrum_id, preprocess_id, model_id)` 明確對應到 NPY 入面嘅 `artifact_id` 同 `array_row_index`。幾何支援層用 `conformer_registry`，並引用座標。草稿 notebook 用自己嘅模組名稱。

## 2.2 每個檔案同預測嘅證據

每個被使用嘅檔案都需要有佢嘅來源 URI、確切版本、SHA256、位元組大小、取得時間同轉換代碼。模型額外需要 checkpoint、特徵 schema、預處理同訓練排除項。輸出要記錄每個通道實際評分嘅查詢數目同結構數目。掛載咗嘅目錄或者載入咗嘅 checkpoint，並唔等於一個運作中嘅模型。

論點 C05. SAFE_COMPLIANT 同 RISK_ON_MAX 係配置標籤。佢哋唔能夠確立許可、授權或者可重現性。論壇對某個數據集嘅引述，並唔會自動涵蓋每個衍生嘅表或者 checkpoint。每個 artifact 都要保留適用嘅來源條款同確切嘅比賽引述。今次審閱冇重新驗證所有之前引用過嘅論壇裁定；因此唔保留「100% 嘅來源都獲准許」呢個概括性斷言。

較早前嘅 289,456 張質譜同 138,299 個分子身份數字，同樣唔能夠確立譜庫全面涵蓋。今次審閱冇佢哋所綁定嘅來源版本、去重規則同執行收據。佢哋仍然係歷史來源論點。新結果必須報告喺相同規範化之下嘅唯一分子身份數目，以及喺已標籤 panel 上額外答啱嘅分子身份數目。

## 2.3 生物知識作為額外先驗

GNPS 可以連接實驗質譜同結構。MetaCyc 描述反應同代謝途徑；BRENDA 描述酶關係；LOTUS 描述生物出現記錄；AlphaFold 提供預測嘅蛋白質結構。呢啲關係嘅證據水平各有不同。蛋白質結構並唔會直接預測小分子嘅 MS/MS 質譜，亦唔能夠確立代謝物嘅生成。如果冇觀測到嘅溯源，候選先驗就唔可以將某個生物當作已觀測到嘅事實引入。

LightRAG 可以連同來源引用一齊檢索呢啲關係。佢唔係新嘅實驗測量。源自同一份出版物嘅副本，唔算係獨立確認。缺失嘅知識檔案要標示可得性狀態；零分唔可以暗示生物學上嘅反駁。

## 2.4 Schema、譜系同執行檢查

寫入程式喺寫 Parquet 之前，會將 Polars 表轉型 (cast) 成所需嘅 Arrow schema。呢個 schema 遵從規範性嘅欄位次序、數據類型、可空性規則同版本哈希。驗證器將檔案同佢哋嘅 manifest 比較，檢查主鍵同外鍵，並喺推論模式下拒絕訓練表。佢嘅 fixture 會刻意改動 schema 哈希同檔案位元組。私有嘅 COCONUT 試點另外有一次 48 個檔案嘅回讀 (readback)。合約、呢個有界嘅數據輸出，同完整嘅產生者遷移，各自有獨立嘅證據記錄。

```python
    arrow=frame.to_arrow().cast(expected)
    pq.write_table(arrow,path,compression='zstd',compression_level=3,row_group_size=65536,version='2.6')
```

[規範性 schema](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/schema.json) · [驗證器](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/validate.py#L22-L43) · [CPU 合約證據](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/pull/138) · [試點回讀證據](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/reports/mass_factory_20261207/dataset_readback.json)
