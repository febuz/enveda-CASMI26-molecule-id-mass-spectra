# 5. 模型、特徵同受控嘅自我改進

## 5.1 證明各通道真正運作

論點 C10。羅列 UltraMS、DreaMS、MIST、JESTR、ICEBERG 同 GLACIER，並唔等於有咗一個運作中嘅 ensemble。每個評分器都必須提供確切嘅 checkpoint、預處理約定，以及喺共用候選分子身份上嘅分數表。早前嘅 L2_tims 報告，喺 AgentBus 2072 入面，T = 0.850、ALL = 0.767。如果數據集定義、候選全集同指標唔一致，呢啲數字就既唔係官方 MRR，亦唔係 0.80 已經接近嘅證據。

歷史 panel 報告提到 84 個特徵入面保留咗 59 個，R3DEV 係 0.6608，FRESHDEV 係 0.4578。R3DEV 嘅基線喺唔同記錄之間有出入：0.4405 同 0.4419。所以喺有配對嘅查詢結果之前，未四捨五入嘅增益同顯著性仍然未確認。bootstrap 入面正差異嘅比例等於 1.0，唔會自動等於頻率學派嘅 p 值 1.0。FRESHDEV 多次影響模型選擇，所以係開發數據，唔係未動過嘅確認數據。

## 5.2 可能增加資訊嘅特徵

質譜特徵包括質量誤差、配對強度、中性丟失覆蓋率，同隨能量而變嘅碎片一致性。結構特徵包括分子指紋同分子式相容性。額外嘅通道提供正向質譜分數、類似物支持、儀器背景同生物先驗。要記錄來源家族同可用性。通道之間嘅相關性亦都會顯示冗餘。

要構建有針對性嘅交互項：正向分數乘分子指紋一致程度、加合離子乘中性丟失支持、模型分歧乘譜庫差距 (margin)，同流行度乘質譜支持。唔好盲目噉加入每一個乘積。喺 TRAIN 上擬合轉換，並用分組 OOF 揀選特徵家族。峰分佈嘅高階矩可以描述離散度、偏度同峰度；歸一化、m/z 範圍同峰選擇必須固定。否則，量度規程嘅差異可能會主導呢啲矩，而唔係化學本身。

要用負對照：喺同一分子式組內打亂質譜、只用先驗、喺同一查詢內置換某個通道，同埋移除整個共用來源家族。如果生物通道或者神經網絡通道喺冇正確質譜嘅情況下仍然保留增益，呢個增益可能主要反映先驗或者洩漏。呢個同碎裂識別有所改善係兩回事。

## 5.3 凍結決策邊界下嘅自我改進

學習循環會儲存 OOF 預測、挖掘 hard negative（困難負例），並且將失敗分為生成損失、選擇損失或者排名損失。要由 TRAIN 候選池挖掘同分異構或者等質量 (isobaric) 嘅負例。唔好用評估標籤事後偏向某啲訓練負例或者生成語法。偽標籤仍然係預測，要有獨立嘅來源記錄同權重。

置信度模型用 OOF 數據，估計喺指定嘅候選策略下 top-1 正確嘅概率。要按儀器同條件量度校準度，以及風險對覆蓋率嘅關係。大差距 (margin) 唔等於通用嘅概率。路由 (routing) 可以先處理成本低、置信度高嘅個案，將昂貴嘅評分器留俾唔確定嘅個案，但係需要已量度嘅錯誤成本、已量度嘅運行時間節省，以及一條通用嘅後備路線。

每次晉升都要做同一個凍結嘅比較：額外嘅正確候選結構、保留同失去嘅正確第一名、delta-MRR、區間同運行時間。模型唔會因為試咗十個變體、再只展示最好嘅 DEV 結果，就獲得晉升。要喺凍結選擇程序之後，用一次全新、獨立嘅確認集。

## 5.4 由模型輸出到單一 E5 分數

對於每個組件，E5 builder 會讀取固定嘅特徵次序，檢查可用嘅來源，並且喺候選組內將佢嘅分數歸一化。呢段摘錄將組分數同一個文件記載嘅先驗合併。之後 E0 加入歷史嘅 M1 BIO 信號。重播用 E1U，喺同一批候選結構上得出新嘅次序。組分數冇單位，要經過獨立校準之後，先有概率意義。要將額外嘅通道同一個配對對照組 (arm) 比較，嗰個配對對照組剔走呢個通道，但係保留同一個排名方法。

```python
        frame = frame.with_columns((sum(weights[k]*pl.col('_z'+k) for k in weights)+.15*pl.col('pop_e1')).alias('_e5'))
        frame = frame.with_columns(pl.Series('baseline', add_m1(frame, '_e5', km, .28)))
```

[E5 源碼](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/prepare_e5_full.py#L174-L191) · [模型同特徵登記冊](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L519-L609) · [預測記錄](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2611-L2646) · [E1U 審計](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/results/e_arms_report_E1U.json)
