# 7. 驗證、決賽方案同計算基礎設施

## 7.1 四個證據層級

論點 C12。要區分靜態源碼檢查、功能執行、有標籤嘅質素評估，同官方比賽分數。AST PASS 並唔證明可以執行；kernel 運行完成並唔證明排名好；DEV 增益並唔證明官方分數。每條記錄都要將 notebook 版本、源碼 hash、數據 hash、候選策略、特徵同 checkpoint，綁定到適當嘅證據狀態。

反覆使用嘅 R3DEV 同 FRESHDEV panel，喺有記錄佢哋點樣被使用嘅情況下，可以支持開發。如果佢哋影響過模型選擇，就唔好叫佢哋做未動過。同一個分子身份嘅所有質譜同規範別名，要放喺同一個 split。對困難條件，要加入骨架 (scaffold) 同來源 holdout。由推理資產移除 truth_* 欄係必要，但係唔足夠：衍生特徵、checkpoint 同生成庫可能已經見過同一個正確答案。

## 7.2 配對量度

要報告每個查詢喺基線同新模型下嘅倒數名次 (reciprocal rank)、選擇前同選擇後嘅候選召回率、喺 60 同 25 嘅召回率，另加 top-1。用重抽樣分子身份或者骨架簇，嚟計算區間。純排名消融用相同嘅候選結構；生成消融就報告改變咗嘅候選池。咁樣可以睇到召回率提高同額外混淆性負例之間嘅取捨。

要按運作條件報告數量同唔可用嘅標籤。未知嘅私有類別權重，唔可以賦予虛構嘅分數值。單一個公開排行榜總分，並唔能夠識別呢啲權重。只可以將混合比例當作明確嘅敏感度情景嚟發佈。要同時報告完整結構召回率同指標召回率，因為佢哋嘅正確答案定義唔同。

## 7.3 決賽方案狀態

Finalist-1-Safe-060 同 Finalist-2-RiskOn-RC9-10 係執行配置名稱。之後嘅正式分數見最後一章。佢哋嘅名稱同 24 個 cell，並唔證明分數高於 0.60。早前印出嚟嘅短 notebook hash 唔會再用：重新構建會改變有關嘅 bytes。最終 manifest 必須包含實際提交嘅完整 hash。

早前 V39bc 嘅執行撞到 CatBoost 嘅查詢上限：1,136 個候選結構超過 1,023 嘅上限。打咗補丁嘅後備方案或者重新啟動，屬於新一次運行，唔會繼承成功嘅執行。所以標住 RUNNING 嘅歷史進度表，唔會當作而家嘅結果保留。Panel 結果仍然係報告出嚟嘅 DEV 量度，受第 5 章嘅限制所約束。

## 7.4 硬件狀態同時間有關

AgentBus 2098 報告，node2 喺 2026 年 12 月 8 日 06:26 UTC 經過電源循環 (power cycle) 之後恢復，包括一次成功嘅兩塊 GPU 冒煙測試 (smoke test)；訊息 2100 描述咗調度已經恢復。呢個係有日期嘅運作報告，唔係我哋自己嘅模型質素量度，亦唔保證之後仍然可用。共用 GPU 調度仍然由現有嘅隊列負責人負責。

TPU 先導試驗有源碼同準備好嘅數據。早前嘅合成優化器步驟只證明相容性，唔係喺分子數據集上訓練。佢嘅訓練 session 消失咗，而替代嘅資源分配失敗；喺呢個證據狀態下，冇我哋自己訓練出嚟嘅 TPU checkpoint。單憑付費 Colab 單位餘額為零，並唔證明所有免費加速器都唔可用。

要記錄加速器、實際後端、batch size、記憶體、運行時間、checkpoint/resume 同失敗狀態。CPU 分子式枚舉同 GPU 神經推理係唔同嘅任務。xTB 同 CREST 唔會自動有 GPU 加速。對排名質素重要嘅，係每個計算秒帶嚟嘅有用額外資訊，而唔係淨係利用率。

PR 135 修復咗 CAS9 CI，並且攔住冇一致性證據 (parity evidence) 嘅歷史 E5 分數。

## 7.5 通過嘅 workflow 證明咗咩

schema fixture 先寫出有效輸出，再刻意改變預期嘅 schema hash 同文件 bytes。程序停咗，就確認驗證能夠捉到無效輸入。CAS9 workflow 同 E5 fixture 分別測試舊版分數嘅准入。結構測試檢查咗 60 個 cell，並且編譯咗 47 個代碼 cell。只有已記錄嘅 fixture 會執行路徑嘅部分。完整數據嘅質譜、硬件同排名成本，會喺獨立嘅運行入面記錄。

```python
    try:schema_validate_bundle(root);checks['schema_hash_binding']=False
    except ValueError:checks['schema_hash_binding']=True
    emit(data)
    with (root/'data/spectra_clean/part-00000.parquet').open('ab') as handle:handle.write(b'corrupt')
    try:schema_validate_bundle(root);checks['file_hash_binding']=False
    except ValueError:checks['file_hash_binding']=True
```

[Schema fixture](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/verify_contract.py#L54-L75) · [運行證據數據模型](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L716-L850) · [CAS9 主 workflow](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48025603630) · [草稿 fixture](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48110993668)
