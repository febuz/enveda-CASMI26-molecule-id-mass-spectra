# 8. 其他基準同類比嘅限制

## 8.1 邊度真正報告過 95% 召回率

論點 C13。其他檢索任務確實可以達到高召回率，但係分母同候選上限決定咗呢個召回率嘅意思。喺表 D.2，XTR 嘅基礎模型 (token budget 1,000) 喺 ArguAna 報告 Recall@100 為 96.4%，喺 Quora 為 99.1%。佢喺十三個 BEIR 數據集上嘅平均值係 67.1%。呢啲係文檔檢索嘅結果，唔係分子召回率或者 MRR@25。可以轉用嘅教訓，係要針對相關候選結構，訓練最初嘅檢索步驟 [R2]。

喺表 6，DeepBlocker 喺結構化嘅 Amazon-Google 數據上報告 97.1% 嘅 blocking 召回率，當中 K = 50，有 68,200 對候選配對。同比較用嘅規則式 blocker 取聯集，可以去到 98.8%，有 77,700 對配對。呢個量度嘅係配對之前真實實體配對嘅保留率，唔係最終識別準確度。呢項研究展示咗互補嘅路線同佢哋嘅成本；喺困難嘅文本數據上，結果就好唔同 [R3]。

呢啲例子支持一個可以測試嘅 CASMI 策略：將候選生成同排名分開訓練同評估，按照共同漏掉嘅正確答案加入新路線，並且量度每個增益要多付幾多額外候選結構。佢哋並唔證明，喺相同候選池大小下，未知分子可以達到 95% 召回率。同樣，ANN 對準確 embedding 近鄰嘅召回率，亦唔係對真正分子身份嘅召回率。

## 8.2 比賽作為設計經驗

OTTO 對唔同嘅推薦行為使用加權 Recall@20。佢嘅任務同加權方式，同「用倒數名次計分嘅單一個正確分子身份」唔同。先取候選聯集、再排名，係一個有用嘅架構想法，但係 OTTO 分數唔可以用數字直接換算成 CASMI 表現。官方比賽頁面係任務嘅主要參考 [R4]。今次審閱唔會作出未經核實嘅 95% OTTO 召回率聲稱。

每個外部比較都要記錄任務、數據集、split、相關答案數目、候選上限、指標、來源同可能嘅 domain shift。冇呢啲欄位嘅吸引百分比，唔係有效嘅比較點。MassSpecGym 仍然係化學泛化更相關嘅基準，佢有獨立嘅檢索、生成同模擬任務 [R1]。

## 8.3 附帶證偽測試嘅想像

論點 C14。分子同佢嘅質譜之間嘅關係，唔係已確立嘅 AdS/CFT 對偶，亦唔係微分同胚 (diffeomorphism)。實驗會損失資訊。雙向模型可能學到一致性，但係呢點並唔證明可以精確逆轉。體 (bulk) 同邊界 (boundary) 最多只可以當作比喻；佢哋並冇為 0.80 嘅分數上限提供證據。

以儀器為條件，係可以具體測試嘅。要由共用嘅參考化合物，學習跨儀器同跨能量嘅質譜差異。校準時要排除確認用分子身份嘅所有質譜，然後比較有校正同冇校正嘅排名。固定嘅 +0.80 ppm 質量漂移或者非對稱窗口，要記錄咗校準物、殘差同不確定度之後，先會變成經驗結果。反卷積唔可以編造缺失嘅資訊。

等變 3D 模型、持久同調特徵同綜合分析 (analysis-by-synthesis) 係研究選項。每個 arm 都需要簡單嘅基線、固定嘅候選預算同負對照。生成器可能會利用佢嘅正向模型嘅錯誤；所以同同一個模擬器一致，並唔係新結構嘅獨立確認。仍然需要外部質譜或者其他獨立觀察。

## 8.4 基準召回率背後嘅分母

歷史評分器用 left join 保留完整嘅查詢全集。如果某個 view 嘅候選檢索冇返回任何行，佢對 MRR 嘅貢獻係零，而且仍然留喺分母入面。呢個係一般嘅量度原則，睇檢索同 blocking 論文嘅時候一樣重要。因此，文檔檢索嘅 Recall@100 同 CASMI 嘅 Recall@25 用嘅係唔同嘅母體。喺將基準結果當作參考之前，要先比較查詢單位、候選預算同相關性判斷。

```python
def summarize(views, cohort):
    u_ = uni.filter(pl.col('cohort') == cohort)
    out = {}
    for name, v in views.items():
        out[name] = u_.join(v.select('_group', 'rr', 'top1', 'top1_ok'), on='_group', how='left').with_columns(pl.col('rr').fill_null(0.0))
    return out
```

[評分器分母](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/e1_r3.py#L92-L106) · [查詢全集同結果](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2395) · [MassSpecGym 基準任務](https://arxiv.org/abs/2410.23326v3)

## 8.5 主要參考文獻

R1. Bushuiev 等人，MassSpecGym，NeurIPS 2024：[來源](https://arxiv.org/abs/2410.23326)

R2. Lee 等人，Rethinking the Role of Token Retrieval in Multi-Vector Retrieval，NeurIPS 2023，表 D.1-D.2：[來源](https://proceedings.neurips.cc/paper_files/paper/2023/file/31d997278ee9069d6721bc194174bb4c-Paper-Conference.pdf)

R3. Thirumuruganathan 等人，Deep Learning for Blocking in Entity Matching: A Design Space Exploration，PVLDB 14(11)，2021，表 6：[來源](https://www.vldb.org/pvldb/vol14/p2459-thirumuruganathan.pdf)

R4. OTTO Recommender Systems，官方比賽：[來源](https://www.kaggle.com/competitions/otto-recommender-system)

呢啲來源支持佢哋各自對應嘅任務同基準論述。佢哋並唔證明我哋嘅決賽方案有同等結果。論壇上嘅說法同未經驗證、針對特定版本嘅結果，刻意冇當作文獻發現。

R5. Chiral mass spectrometry: An overview：[來源](https://www.sciencedirect.com/science/article/pii/S016599361930439X)

R6. Cationic Noncovalent Interactions: Energetics and Periodic Trends：[來源](https://doi.org/10.1021/acs.chemrev.5b00688)
