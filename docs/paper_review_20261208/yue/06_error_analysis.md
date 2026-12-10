# 6. 錯誤分析同證據強度

## 6.1 代碼支持咩

論點 C11。早前嘅十個根因項目係代碼觀察同研究假設，而唔係排行榜差距嘅因果分解。歷史評分器有一個冇縮放嘅流行度項；喺額外評分之前截斷，可能會丟棄候選結構；過早喺指標層面去重，可能會丟棄完整結構嘅變體；以自己領先候選結構為基礎嘅 BIO5 錨點，可能會強化錯誤。呢啲係具體、可以測試嘅機制。佢哋同時存在，並唔能夠確定每個機制令官方分數損失幾多分。

最初嘅決賽草稿有啟動、輸出同整合問題。已完成嘅版本見最後一章。改良咗嘅 CFG 源表示解決咗 JSON/Python 混淆，但係需要做乾淨進程測試 (clean-process test)。遲綁定 CTX 解決唔到第一次截斷。現有嘅分數 hook 並唔能夠證明完整嘅模型推理。對缺失必要特徵嘅容忍度，仍然同原本預期嘅 fail-fast 約定唔一致。呢啲係功能缺陷，要喺歸因效能之前先修正，而唔係留俾將來模型研究嘅問題。

## 6.2 比較公開 notebook

草稿入面有一個表，列出十個公開 notebook，報告分數大約喺 0.465 至 0.531 之間。今次審閱冇完整噉重新驗證佢哋確切嘅 notebook 版本、執行收據同源文件。所以呢個表冇再作為而家排行榜嘅基準發佈。表入面嘅想法仍然係探索方向：類似物檢索、外部質譜、以加合離子為條件、虛擬候選結構、正向評分，同神經 rank-1 替換。

唔可以將唔同 notebook 嘅 +0.004、+0.009 或者 +0.08 增益加埋一齊。佢哋嘅來源、查詢分佈、候選池同其他改動都唔同。一個 notebook 喺幾項改動之後有改善，證明嘅係嗰個完整版本，而唔係單獨嘅消融 (ablation)。同樣，分數冇變，亦唔代表每項改動都冇用：增益同損失可以互相抵消。

## 6.3 三個錯誤表

第一個表按每個有標籤嘅分子，記錄邊個來源最先加入真正嘅指標身份，以及佢喺邊個選擇階段消失。第二個表記錄同一個候選池入面，每個評分器家族前後嘅名次。第三個表記錄運作失敗：資產唔可用、分數覆蓋缺失、無效身份、超時同後備。要將呢幾類失敗分開。

最初比較 Safe 同 Risk-On 嘅時候，要用相同嘅排名模型、權重、差距 (margin) 同打破平手規則 (tie-break)。只改來源集合，然後喺同一個有標籤嘅 panel 上，量度原始聯集、已選候選池同官方指標嘅差異。之後先單獨改變排名。咁樣就可以確定，第二個決賽方案係加入咗互補嘅候選結構，定係淨係調校唔同。

獨立嘅錯誤分析亦會報告負面結果。歷史嘅 MassGuard 執行冇改變任何可見嘅 top-25 清單；呢點並唔能夠證明質素有增益。提交 59513718 之後攞到公開 MRR@25 0.527，按顯示精度同 TB-base 一樣。新嘅決賽方案唔會繼承歷史 V39ac 分數。

## 6.4 正確嘅候選結構喺邊度消失？

collector 將儲存咗嘅上游 panel 同準備好嘅候選池比較。佢嘅標籤會追溯到已對應採集嘅規範結構 (canonical structure)。參考缺少喺第一個文件，代表更早嘅候選池邊界。喺同一個候選池內，名次大於 25，代表排名損失。喺呢個例子入面，45 個參考之中有 41 個已經存在於第一個文件，而且全部 41 個都喺準備階段保留落嚟。第一次追蹤量度嘅，係舊 panel 保留咗啲咩嘅邊界。喺呢個 harness 入面，第 3 類係譜庫同目錄條件，可以包含已回收嘅目錄或者擴展行。

```python
        recovered = [row for row in before if row["cand_key"] == truth]
        after = panel_groups.get(case["gid"], [])
        after_keys = {row["cand_key"] for row in after}
        if not after_keys <= before_keys or any(row["label"] != (row["cand_key"] == truth) for row in after):
            raise ValueError("A case does not reconcile to raw-panel membership and metric labels")
```

[Panel 構建同來源標記](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/archive/2026-12-05/experiments/audit_20261119/harness_t9.py#L323-L431) · [標籤同關係](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L1069-L1114) · [候選結構來源](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L148-L182) · [45 條個案記錄](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/case_evidence.json)
