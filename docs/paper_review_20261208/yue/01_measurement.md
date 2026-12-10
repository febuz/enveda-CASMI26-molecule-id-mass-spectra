# 1. 測量問題同目標分子身份

## 1.1 逆問題

串聯質譜 (tandem mass spectrum) 只係不完整噉觀測到一個分子可能產生嘅離子。分子圖描述原子同化學鍵；構象再加入空間座標。兩者都冇描述成個實驗。加合離子、電荷、質子化位點、碰撞能量、儀器響應同可能出現嘅共同隔離 (co-isolation) 都會影響觀測結果。所以結構解析需要帶有不確定性嘅假設。唔同嘅結構喺測量解析度之內，可能產生極之相似嘅質譜。

MassSpecGym 區分分子檢索、從頭生成 (de novo generation) 同質譜模擬。佢係一個基準同軟件框架，唔係單一嘅排名模型。喺我哋嘅架構入面，檢索或者 M7 提出候選結構，其他模型預測特徵或者質譜，而排名模型就將候選結構排序。呢啲角色需要分開評估 [R1]。

## 1.2 兩個目標同兩種分子身份

論點 C01. 已記錄嘅項目合約用 RDKit 2026.03.3：移除立體化學，將互變異構體規範化，然後比較 InChIKey 頭十四個字元。官方輸出每個分子最多包含 25 個唔同嘅度量鍵 (metric key)。合約嘅實作仍然綁定喺確切嘅版本；本文唔會取代針對特定版本嘅輸出審核。

項目亦都以重建正確嘅完整異構 SMILES 為目標。要保留原始來源 SMILES、規範化異構 SMILES，同一個獨立嘅完整結構分子身份。用度量鍵嚟分組，而唔係用佢取代原本嘅結構。互變異構體、質子化狀態同構象各自獲得唔同但互相連結嘅狀態。未指定嘅立體中心同實驗確立咗嘅構型係兩回事。

論點 C02. 保留立體化學可以避免資訊流失，但係唔能夠確立立體化學上嘅可識別性。一般嚟講，普通嘅非手性 MS/MS 分辨唔到對映異構體。非對映異構體可能有分別，但係唔保證某個實驗提供到足夠嘅資訊。當冇手性證據嘅時候，輸出必須保留呢種不確定性。要將對立體唔敏感嘅比賽度量，同完整結構嘅正確性分開報告 [R5]。

## 1.3 操作類別

我哋用三種研究條件。條件 1 保留一張屬於真實分子身份、來自獲准許嘅唔同來源嘅參考質譜。條件 2 移除嗰啲質譜，但真實結構仍然可能留喺凍結咗嘅目錄 (catalogue) 入面。條件 3 額外移除相近嘅參考類似物。喺第三個條件之內，要另外報告真實結構到底有冇存在於目錄入面。

論點 C03. 呢啲研究條件唔係直接觀測到嘅隱藏比賽標籤。流行度為零，並唔能夠確立結構係新穎嘅。譜庫相似度低都一樣唔能夠確立。條件係由來源版本、排除規則、已標籤嘅分子身份同目錄成員資格所界定。路由器 (router) 只可以用可得嘅測量特徵，而且喺唔肯定嘅時候，必須保留一條通用路徑。

## 1.4 分析單位

一個分子可能有幾張質譜。分數可以逐張質譜產生，但係最終排名同主要評估都係按 molecule_id 運作。重複測量提供資訊，但唔會喺主要分母入面增加額外嘅票數。分子、質譜同候選配對要分開報告。呢個區分亦都避免將 M7 嘅規模同特徵檔案嘅行數混為一談。

## 1.5 由來源結構到度量鍵

呢段節錄將 SMILES 讀成圖，喺嗰個局部圖上移除立體資訊，將互變異構體規範化，然後推導出 InChIKey14。來源輸入同完整結構仍然留喺上游嘅 `chemical_structure` 入面。因此，基於度量配對得出嘅比賽名次，描述嘅係分組後嘅分子身份。v1 定義同分子身份測試顯示呢個區分係喺邊度引入。

```python
  m=Chem.MolFromSmiles(s)
  if m is None:return None
  Chem.RemoveStereochemistry(m);m=TAUT.Canonicalize(m)
  k=Chem.MolToInchiKey(m)
  return (k[:14],Chem.MolToSmiles(m,isomericSmiles=False)) if k else None
```

[度量原始碼](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/campaign_20261117/numeric_contract.py#L17-L25) · [結構同鍵](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L1149-L1282) · [分子身份 fixture 同 CI](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48110993668) · [Notebook 個案](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/CASMI26_code_review.ipynb)
