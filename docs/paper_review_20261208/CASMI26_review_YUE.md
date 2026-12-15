# CASMI26：批判性論文評審（粵語版）

十二章 | 2026 年 12 月 10 日，12.1b 補上 2026 年 12 月 15 日嘅私測結果 | 研究目標 0.80

各章將量度、候選覆蓋同排名，連返原始碼、數據模型同證據。配套嘅 notebook 逐個計算 45 個有標籤嘅 DEV 個案，並且逐個代碼塊評審初稿。呢個粵語版譯自英文版；如有出入，以英文版為準。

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


# 4. M7：受約束嘅生成同域縮減

## 4.1 界定域

論點 C08. M7 搜尋嘅係一個有界嘅分子圖集合，而唔係任意嘅 SMILES 字串。幾個字串可以描述同一個結構。要聲明元素、最大原子數目、電荷、自由基、允許嘅狀態同立體化學嘅處理方式。將呢個有限嘅目標集合稱為 Ω0。要區分實際探索咗嘅子集：受時間限制嘅生成器唔需要枚舉 Ω0 嘅全部。

三條路徑係保留現有結構、譜庫檢索同生成新結構。保留係貫穿各條路徑嘅品質要求，而唔係獨立嘅檢索結果。M7 會連同生成器版本、母體結構同推導操作，插入有效嘅新圖。呢啲欄位冇一個能夠確立天然存在。

## 4.2 七個框架，唔重複計算

所討論嘅框架係化學、物理合理性、量子力學、電子結構規則、化學計量、穩定性/能量同質譜一致性。佢哋互相重疊：電子規則部分屬於化學同量子力學；穩定性涉及物理同量子化學。保留呢七個報告標籤，但係每個具體測試只配一個規則 ID。最終嘅排除係所有適用嘅硬性規則中失敗者嘅聯集。

寫成 Ωj = Ω(j-1) ∩ Cj 同 Nj = |Ωj|。總縮減係 1 - Nfinal/N0；絕對數目係 N0 - Nfinal。如果係以上一個階段為條件嚟量度，中間嘅存活比例就會準確噉相乘。將分開量度嘅邊際通過率相乘，會假設獨立性，而喺呢度係冇理據嘅。分母為零嘅比率係未定義嘅。

論點 C09. 要區分 PASS、FAIL、UNKNOWN 同 NOT_APPLICABLE。只有適用而且有理據嘅硬性 FAIL，先會移除一個候選結構。缺失嘅同位素數據、不確定嘅加合離子、不完整嘅碎裂同失敗嘅計算，唔可以自動變成 FAIL。如果 N0 = P + U + F，其中 F 係被排除嘅候選結構（每個只計一次），U 係未解決嘅候選結構，目前嘅縮減就係 F/N0。最終嘅規則判定可能產生一個介乎 F/N0 同 (F+U)/N0 之間嘅縮減。呢個係確定性嘅不確定範圍，唔係統計上嘅置信區間。

## 4.3 量化重疊

考慮 1,000 個候選結構：規則 A 排除 160 個，B 排除 120 個，而有 40 個兩者都唔通過。佢哋嘅聯集排除 240 個，即係 24%；剩低 760 個。先套用 A，歸因結果係 160 同 80。先套用 B，歸因結果係 120 同 120。總縮減唔變，但邊際歸因會變。如果有 60 個未解決嘅候選結構，可能嘅縮減係 24% 至 30%。呢啲係說明用嘅數目，唔係 CASMI 嘅測量結果。

單就覆蓋函數 (coverage function) 做對稱歸因嘅話，每個失敗於 k 個唔同規則嘅被排除候選結構，可以向每條規則貢獻 1/k。當所有規則結果都已知嘅時候，呢個就係呢個特定聯集博弈 (union game) 嘅 Shapley 歸因。喺個例子入面，A 得到 140，B 得到 100。呢個唔係對 MRR 影響嘅估計，亦唔能夠支持因果識別嘅論點。UNKNOWN 嘅結果令到無法得出完整嘅點歸因 (point attribution)。

## 4.4 歷史數目唔能夠確立乜嘢

草稿報告咗 378,182 個候選結構-質譜配對，同 188,932 個存活配對：喺算術上係 50.042% 嘅縮減。今次論文審閱冇重現原本嘅行身份 (row identities)、規則遮罩 (rule masks)、輸出哈希或者正確答案保留率。因此，呢啲數目仍然係一個已報告嘅實驗，而唔係經過驗證嘅分子域縮減。一個標示為漏斗嘅 dataframe，同樣唔能夠確立量子化學驗證已經完成。

同樣道理，唔好將 2,764,724 個擴展產物，同一個並唔相同、規模係 25,000 嘅 CSI 先驗群體比較。譜庫上限係一種選擇，缺失嘅 Atlas 分數代表可得性損失，而 MassGuard 降低名次並唔會移除任何結構。每個縮減論點都要指明一個起始域、一個計數單位，同前後一致嘅分子身份。亦都要量度每條規則丟棄咗幾多個真實結構。

## 4.5 量子化學作為經過測試嘅支持

價態、原子計數同加合離子質量平衡係成本低嘅初步測試。之後先喺候選短名單上進行構象優化同半經驗計算。鍵解離能唔係活化能壘；基態能量唔係碎片強度。只可以喺一致嘅反應、組成、電荷、方法同校正慣例之內比較能量。SCF 失敗、缺失嘅參數同不確定嘅過渡態，都會得出 UNKNOWN。

喺適用嘅假設之下，RRKM 描述取決於內能同狀態密度嘅速率。儀器嘅碰撞能量設定，並唔係每個離子嘅確切內能。質子化位點、競爭途徑、檢測同時間尺度依然重要。因此，喺冇經過驗證嘅誤差模型嘅情況下，一個簡單嘅 xTB 描述符唔可以對已量度嘅峰施加硬性禁止。相對於成本，當量子特徵能夠喺固定候選結構上改善 MRR（包括未見過嘅骨架）嘅時候，佢哋先值得投入計算資源。

能量轉移同競爭途徑嘅不確定性，喺實驗 CID 熱化學入面同樣明確地重要 [R6]。

## 4.6 代碼入面嘅規則漏斗

每條規則為每個唯一嘅查詢-候選配對返回一個狀態。只有適用嘅硬性失敗，先會喺框架之內進入聯集。代碼將重疊嘅失敗只計一次，將未解決嘅個案分開記錄，並將共同失敗按 1/k 歸因。用 1,000 個說明用配對嘅測試，喺兩種規則次序之下，都檢查到 240 個排除同 760 個存活者。CASMI 嘅縮減需要來源群體、規則、集合哈希，同喺真實數據上執行得出嘅正確答案保留率。

```python
    for r, h, st in zip(ids, hard, S):
        if not h: continue
        fail[M7_RULES[r]["framework"]] |= st == int(Status.HARD_FAIL); unk |= st == int(Status.UNKNOWN)
    out = funnel_from_fails(fail, unk); rev = funnel_from_fails(fail, unk, order=FRAMEWORKS[::-1])
    assert rev["N7"] == out["N7"], "the union cannot depend on order"
```

[固定版本嘅 M7 代碼](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L222-L247) · [候選集合同生成關係](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2448) · [算術 fixture 同 CI](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48110993668)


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


# 9. 通往 0.80 MRR 同 95% 召回率嘅可測試路線

## 9.1 係目標，唔係預測嘅極限

論點 C15。MRR@25 嘅 0.80 係一個抱負（ambition）。呢篇綜述冇推導任何理論上限，亦冇預測幾時可以達到。早前嗰份歷史分數表，包含一啲冇逐行重新核對收據嘅版本，仲將分數上升因果歸咎於個別模組。所以呢份表唔會再當作完全驗證過嘅時間序列重新發表。歷史記錄仍然留喺原本嘅檔案入面；而家嘅分數表要求每一行都連結到確切嘅 notebook 版本、source hash 同官方分數收據。

已報告嘅歷史 Track-A 範圍約 0.383-0.385，值得去研究；但係佢唔係對新架構嘅量度。最後一章列出項目帳戶經核實嘅提交紀錄。問題係：喺生成同最終排名之間，邊啲可量度嘅失敗必須消除，0.80 先有可能達到。

## 9.2 精確分解

考慮一個有標籤嘅 panel，包含 n 個分子，每個分子有一個正確嘅指標身份。令 Rpool 為正確分子身份出現喺有 K 個候選結構嘅工作候選池入面嘅比例，K 至少係 25。令 S25 為呢啲已涵蓋到嘅分子身份入面，喺最終 top 25 入面保留落嚟嘅比例。令 C25 為單計 top-25 命中嘅平均倒數名次（mean reciprocal rank）。準確嚟講：

MRR25 = Rpool × S25 × C25 = R25 × C25.

呢個分解用同一批查詢，亦唔假設任何獨立性。如果零命中，C25 冇定義，會報告為 null，而 MRR 係零。一個預知答案嘅 oracle，如果將每個涵蓋到嘅正確答案都放喺名次 1，最多只能得 Rpool 分。正確答案從未進入候選池嘅查詢，無論排名模型質素幾好，貢獻都係零。

論點 C16。當 R25 = 0.95 而目標 MRR25 = 0.80 時，C25 必須等於 0.80/0.95 = 0.842105。呢個唔係 top-1 準確率：佢係喺命中入面對 1/r 取平均。單靠高召回率並不足夠，因為大部分涵蓋到嘅正確答案都必須排得非常前。

令 T1 代表所有查詢嘅 top-1。其他 top-25 命中，每個最多貢獻 1/2。因此 MRR25 最多係 (R25 + T1)/2。呢啲目標要求 T1 至少係 2×0.80 - 0.95 = 0.65。由於每個其他命中最少貢獻 1/25，完全相同嘅 R25 同 MRR 亦意味住 T1 最多係 (25×0.80 - 0.95)/24 = 0.79375。呢啲係必要嘅代數界限，唔係我哋模型嘅預測。

## 9.3 95% 出現喺邊度好重要

原始聯集入面 95% 嘅召回率，同最終 top 25 入面 95% 係唔同嘅。純粹為咗說明，假設聯集召回率係 0.95，揀選到 60 個會保留當中 98% 嘅正確答案，再揀選到 25 個會保留餘下嘅 99%。噉 R25 = 0.95×0.98×0.99 = 0.92169。要達到 0.80 MRR，條件倒數名次（conditional reciprocal rank）要約 0.867971，而 top-1 至少要 0.67831。

相反，如果 Rpool 只係 0.75，即使排名模型完美都達唔到 0.80。所以應該先量度，再加複雜度：要確定正確答案喺不設限嘅來源聯集、有預算限制嘅候選池、top 60 同 top 25 入面嘅覆蓋率。冇講明候選池邊界嘅召回率，並不足以用嚟分配資源。

## 9.4 建立召回預算

每條路線都要保存佢所找回嘅有標籤正確答案集合。路線 B 相對 A 嘅額外價值，係 B 找回但 A 冇找回嘅比例，而唔係 B 單獨嘅召回率。十個相關嘅 encoder 唔會帶嚟十次獨立嘅機會。要量度大家一齊漏咗嘅分子身份，並按訓練家族、目錄來源同生成原理將路線分組。

有一個情景可以說明成本。如果一個額外來源獨自為所有查詢嘅 4% 加入正確分子身份，而每個新命中都拎到名次 1，同時冇任何現有名次變差，噉最多可以增加 0.04 MRR。實際上，新命中通常排得較低，而且可能擠走其他候選結構。所以更高嘅原始召回率可以同更低嘅 MRR 並存。

對於目錄入面冇嘅結構，M7 必須生成真正全新嘅完整圖。同一指標組別入面新嘅 SMILES 寫法，或者額外嘅立體構型指派，都唔會增加官方嘅候選召回率。新嘅指標正確答案、完整結構正確答案同生成出嚟嘅重複項，要分開量度。要為受流行度先驗照顧得唔夠嘅家族保留探索空間，而且唔好將流行度配額稱為保證第 3 類覆蓋。

## 9.5 減少排名損失

喺候選池固定嘅情況下，用實際可得嘅譜庫、分子指紋、forward、類似物同儀器通道訓練一個 OOF meta-ranker。罕見但正確嘅候選結構，必須可以靠取決於質譜嘅證據勝出。要用困難嘅同分子式負樣本，同會令 forward 模型混淆嘅類似物嚟訓練。要檢查來源嘅流行度會唔會掩蓋咗改善嘅真正原因。

之後有一個分支（arm）會結合多個能量同加合離子。增益必須喺同一批分子上量度，並只用一行主要評估，而且喺缺少量度 view 嗰陣仍然要穩健。只係訓練先有嘅 view，唔可以變成隱含嘅要求。儀器同質量誤差特徵要用 TRAIN 標準品校準，而唔係用隱藏嘅分子身份。

置信度路由器可以將昂貴嘅 forward 或 3D 計算，留畀同時有高不確定性同預期決策價值嘅查詢。要喺同一個固定時間預算下，比較路由同完整執行。過早用廉價方式退出，可能會保護咗一個錯誤嘅譜庫鎖定。要報告選擇性 top-1 錯誤、後備頻率、節省咗嘅運行時間，以及對所有其餘查詢嘅影響。

## 9.6 95% 需要乜嘢證據？

論點 C17。400 個入面有 380 個嘅觀察召回率係 95%，但係唔能夠確立總體召回率至少 95%。喺獨立 Bernoulli 假設下，雙側 95% Wilson 區間嘅下界約為 92.4%。相關分子同共用嘅骨架可能進一步減少有效資訊。要用預先指定嘅 panel、數目同 cluster 區間，而唔係事後先揀有利嘅子 panel。

要宣稱至少 95%，喺一個站得住腳嘅抽樣模型下，合適嘅置信下界必須超過目標。冇標籤而且可見嘅示例 test 集提供唔到嗰種證據。訓練重疊，或者一個被反覆參考嘅 DEV set，亦會削弱對名義區間嘅解讀。當冇正確答案可用時，要報告 null 同埋原因。

類別平均可以掩蓋咗缺陷。考慮一個純屬假設嘅混合，比例係 0.30、0.40 同 0.30，各類 MRR 值係 0.99、0.80 同 0.40。總計係 0.737。前兩類固定嘅話，第三類必須達到 0.61，先可以得到 0.80。呢啲比例唔係對私有 test 集嘅估計。呢個例子只係展示一個困難嘅子群組，可以點樣決定整體目標。

## 9.7 實施同停止準則

首先修復執行合約：乾淨嘅設定、每個分子一行匯出，以及強制嘅模型覆蓋。跟住量度喺第一個截斷點之前嘅候選結構構建，同時保留原始嘅完整結構。之後用同一個排名模型比較各來源路線。到咗呢步，先去優化排名、置信度路由同揀選出嚟嘅量子特徵。每一步都有一個凍結嘅基線，同量度過嘅時間預算。

當一個生成分支喺議定嘅預算下，冇再加入任何正確嘅指標身份，就要停止擴大佢。當一個排名分支嘅配對區間，同現有正確 top-1 預測嘅損失，都唔支持有實際效益，就要停止。當一個量子分支只係改善咗描述符 RMSE，下游冇增益，就要停止。當一個來源分支額外嘅行，大部分只係提供重複項或者相關嘅投票，就要停止。

所以決策報告一定要包括原始聯集召回率、揀選保留率、top-60 召回率、top-25 召回率、top-1、C25、MRR25、完整結構質素同成本。每個數值都要列明 cohort、日期、source hash 同證據狀態。噉樣就令 0.80 變得具體：令更多正確結構可以涵蓋到、保存佢哋嘅證據，同埋喺夠早嘅階段將佢哋排得靠前。可行性仍然係一個實驗問題。

## 9.8 配對結果同 RMSE

我哋喺一個聲明咗嘅 750 個 view 嘅 panel 入面，每類讀取 15 個唔同嘅乾淨 R3DEV view。基於 hash 嘅揀選喺排名之前。下面呢段摘錄展示 R25 同 MRR 喺各查詢上點樣計算。喺 notebook 入面，缺失嘅候選結構貢獻零 RR。對於 RMSE，將名次 1 嘅絕對質量誤差嘅平方，喺有有效數值嘅 view 上取平均，再開平方根。每個個案都會並排顯示名次、倒數貢獻、質量誤差同平方貢獻。

```python
def rr_at_25(rank):
    return 1.0 / rank if rank is not None and 1 <= rank <= 25 else 0.0

def rmse(errors):
    values = [value for value in errors if value is not None]
    return sqrt(mean(value ** 2 for value in values)) if values else None
```

[附所有個案嘅可運行 notebook](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/CASMI26_code_review.ipynb) · [來源脈絡同 45 個個案記錄](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/case_evidence.json) · [指標欄位同範圍](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L806-L850)

| 類別 | 喺候選池入面 | 質量 MRR | 質量 RMSE | E0 MRR | E0 RMSE | E1U MRR | E1U RMSE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 13/15 | 0.0044 | 0.653 | 0.5957 | 1.400 | 0.5779 | 4.494 |
| 2 | 14/15 | 0.0000 | 0.725 | 0.6911 | 1.918 | 0.6284 | 2.280 |
| 3 | 14/15 | 0.0039 | 0.866 | 0.2318 | 3.595 | 0.4400 | 3.595 |

MRR 即係 MRR@25。RMSE 欄嘅單位係 ppm。按質量排序喺佢自己嘅殘差上勝出，但係只會將好少正確分子身份放喺名單前面。喺呢個細嘅選樣入面，E1U 較常將第 3 類嘅參考結構提前，而喺第 1 同 2 類就輸畀 E0。呢 45 個個案係刻意組成嘅類別均衡示例。結論係關於對呢啲 view 用固定候選結構做嘅配對重播。


# 10. timsTOF 量度誤差同精密度

## 10.1 匯出檔帶有乜嘢資訊

論點 C18。被檢視嘅 CASMI 匯出檔提供前體離子 m/z、加合離子、極性、儀器類型、碎片 m/z、歸一化強度、基峰強度，同埋帶有原始能量欄位嘅能量清單。訓練檔額外提供結構、來源同已報告嘅前體離子質量誤差。示例 test 檔提供分子同質譜 ID。直接嘅 MS1 同位素包絡、保留時間、1/K0、CCS、隔離窗口、採集時間同 profile 峰寬，喺已檢查嘅 schema 入面都冇。timsTOF 儀器標籤為每張質譜提供背景脈絡。

TIMS 利用電場，喺氣流入面分離離子。喺所描述嘅 PASEF 架構入面，離子可以並行累積，然後喺唔同嘅遷移率窗口入面被揀出嚟做碎裂。四極桿隔離前體離子，而 TOF 量度質荷比。PASEF 研究促使我哋將能量清單同遷移率記錄落嚟，作為量度背景。要確定一行 CASMI 數據嘅採集模式，需要有來源記錄。 [R7]

如果有遷移率量度，就要保留 1/K0、校準物、漂移氣體、加合離子同電荷態。CCS 取決於嗰個離子狀態同量度程序。要將觀察值連同校準後嘅不確定度一齊比較，亦可能同預測嘅 CCS 分佈比較。噉樣可以為部分結構同分異構體加添資訊。對於冇遷移率量度嘅查詢，呢條通道仍然用唔到。 [R8]

## 10.2 將量度誤差連繫到成因

論點 C19。前體離子質量偏差係同參考值之間嘅系統性偏離。精密度描述喺指定條件下重複量度嘅離散程度。質量解析度需要有峰寬，或者有能夠分辨相近離子嘅實證。經過四捨五入同歸一化嘅峰列表，可以支持評估欄位質素、殘差同一致性。原始量度精密度同實際解析度，需要額外嘅資訊。 [R9]

ppm 比例誤差嘅絕對質量，會隨 m/z 上升而增加。恆定嘅 Da 誤差，喺低 m/z 時 ppm 效應更大。加合離子互換、同位素體選擇同多個電荷態，都需要各自獨立嘅離子假設。共隔離可能引入第二系列嘅碎片。檢測閾值、質心化、選峰同基峰歸一化，都會影響所儲存嘅峰列表。對於每個機制，都要指明邊個觀察可以證實佢。

第二系列連貫而且強烈嘅碎片，可以顯示有共隔離。計劃中嘅測試，會比較同一個分子、能量相配嘅 view 之間未能解釋嘅強度，並用兩張有標籤嘅參考質譜模擬出嚟嘅混合物作為陽性對照。原始 MS1、保留或者遷移率資訊，可以加強呢個區分。一個不足夠嘅碎裂模型亦可以產生呢個模式。要保留一個不確定性特徵。 [R10]

能量清單係觀察嘅一部分。結合多個設定嘅質譜，要保留原始清單、範圍、能量個數同一個可用性指標。平均能量係一個摘要特徵。要喺每個能量下重建，就需要分開儲存嘅質譜。做儀器遷移時，首先要比較相配嘅結構、加合離子同重疊嘅能量。噉樣可以減少由化學來源差異帶來嘅混淆。

## 10.3 推導同評估質量殘差

為一個有標籤嘅中性參考結構計算單同位素質量 M。喺明確指定嘅加合離子假設下，離子值係 x = (n × M + Δion)/|z|。離子項只計算電子一次。簇離子嘅 n 大過一。帶符號殘差係 e = 10^6 × (observed m/z − x)/x，單位 ppm。亦要保留以 mDa 計嘅差值，用嚟區分比例同偏移。

已固定版本嘅 Enveda-180 校準來源，引出一個關於正離子甲酸鈉參考嘅假設。一個電子質量約為 0.54858 mDa。對於單電荷離子，呢個相當於 m/z 250 嘅 2.19 ppm，同 m/z 750 嘅 0.73 ppm。恆定嘅 +0.80 ppm 同質量嘅依賴關係唔同。處理版本、錨點同殘差，決定一個偏移會唔會適用於某個來源檔。 [R11] [R12]

擬合時，喺每個加合離子內，按每個分子身份取殘差中位數。比較以 ppm 計嘅常數、以 mDa 計嘅常數，同兩者嘅穩健組合。報告入面要保持較重嘅檢測尾部可見。要列明 m/z 區段、極性同加合離子。有 run 同時間數據嘅話，就用重複量度嘅標準品估計精密度，並且留起完整嘅 run 或批次嚟測試漂移。恆定嘅來源校正冇時間成分。

對於兩個誤差方差相等、互相獨立嘅技術性量度，Var(x₁ − x₂) = 2σ²。將差值嘅標準差除以 √2，就可以估計 σ。如果要穩健嘅中心離散度，可以用 1.4826 × MAD 試同一個計算。共同嘅校準誤差，喺差值入面大致上會抵銷。亦要將絕對殘差同標準品比較。如果協方差未知，就報告差值嘅離散度，唔好將佢轉換成 σ。

對於 TOF，一個簡單嘅局部校準係 x = a(t − t₀)²。喺 a 同 t₀ 固定嘅情況下，一階傳播係 σx/x ≈ 2σt/(t − t₀)。呢個模型需要飛行時間或者 profile 數據，同埋校準參數各自嘅不確定度。解析能力 R = x/Δx 要用一個列明咗嘅峰寬慣例，例如 FWHM。匯出嘅相鄰質心之間嘅間距，取代唔到嗰個峰寬。

## 10.4 審核有標籤嘅訓練來源

論點 C20。呢個審核量度嘅係已經處理過嘅 Enveda-180 訓練記錄。佢只用明確標示為 timsTOF 嘅行，並將規範分子身份分成擬合同診斷兩部分。兩部分都會檢查 source hash、已記錄嘅排除項、加合離子同參考結構嘅中性狀態。天然產物示例同競賽 test 數據唔屬於計算範圍。預先指定嘅比較將半寬固定為 3.8 ppm，以便喺相同窗口下量度置中程度。node2 審核為 6,000 個原始 key 處理咗 32,582 行。擬合部分包含 4,156 個規範分子身份。診斷部分包含 1,844 個互不相交嘅分子身份同 10,066 行。表入面嘅中位數係未校正嘅帶符號殘差。其餘各欄顯示落喺同一質量窗口入面嘅質譜行比例。

| 加合離子 | 行數 | 中位數 ppm | 零 | +0.80 ppm | 電子 | 擬合 mDa + ppm |
| --- | --- | --- | --- | --- | --- | --- |
| [M+H]+ | 6,134 | 2.27 | 97.44% | 99.82% | 99.93% | 99.92% |
| [M-H]- | 1,932 | 0.77 | 99.90% | 99.90% | 99.90% | 99.90% |
| [M+Na]+ | 136 | 0.78 | 92.65% | 96.32% | 93.38% | 95.59% |
| [2M+Na]+ | 1,864 | 0.70 | 96.24% | 96.14% | 96.14% | 96.35% |

對於 [M+H]+，喺每個分子身份權重相等嘅情況下，+0.80 ppm 令覆蓋率提高 2.46 個百分點。配對嘅 95% bootstrap 區間係 1.75 至 3.19 個百分點。對於 [2M+Na]+，覆蓋率輕微下降，而區間包含零。電子模型同擬合模型係互為替代嘅方案，各有結果。校正之前，全部 10,066 行嘅絕對誤差都喺 20 ppm 以內。所以，呢個窄窗口測試顯示，喺呢個 panel 上，較闊嘅 30 ppm 窗口冇覆蓋率增益。

重新計算出嚟嘅前體離子殘差，同所提供嘅前體離子殘差之間，絕對差值嘅中位數係 1.58 ppm。用訓練欄嘅模型，應該先確立佢嘅定義、符號同參考質量。診斷行描述嘅係一份已經處理過嘅供應方匯出檔。大部分質子化嘅行，都喺 m/z 200 至 400 之間。呢啲差異促使我哋按加合離子同來源分開測試，並且喺更高質量同其他化學範疇上做額外驗證。

## 10.5 將峰一致性轉化為特徵

論點 C21。使用一對一嘅峰配對。對每個候選結構，計算被解釋嘅強度、有支持嘅碎片數目、穩健殘差離散度同中性丟失一致性。當電荷同誤差項一致嘅時候，共同嘅加性誤差可能會喺前體離子減碎片入面抵銷。所以嗰個差值需要自己嘅誤差模型。避免用嗰啲其後會支持某個候選結構嘅同一批隨機碎片配對，嚟估計偏移。

做診斷嗰陣，每個分子身份揀一對唔同嘅匯出，要有相同嘅完整來源結構、加合離子同已記錄嘅能量清單。每張質譜最多配對 20 個強峰，容差係 max(0.002 Da, 20 ppm) 以內。一個固定嘅 0.05 Da 偏移用作比較對照。嚴格揀選之後，有 11 個分子身份有合資格嘅配對。配對得出 154 個匹配，而偏移之後只有 1 個。已匹配偏差嘅絕對值中位數係 2.29 ppm，而佢嘅第 95 百分位係 13.95 ppm。匹配容差同選峰界定咗呢個分佈嘅範圍。儀器精密度需要另外識別出嚟嘅重複量度。

診斷行當中，有 2,829 行有至少一個高過前體離子加 2 Da 嘅峰。喺 2,632 行入面，能量清單包含多個數值。呢啲係初步篩選嘅訊號。對於偏高嘅峰，要檢查前體離子同加合離子嘅語義、共隔離，同匯出處理。要將原始峰連同質素遮罩一齊保留，噉樣任何剔除規則，都可以評估佢對正確答案嘅保留情況。

候選結構嘅特徵包括原始 m/z、喺已報告離子形式下嘅殘差、喺預先指定嘅有限替代離子形式下嘅殘差、一個不確定性指標、可用 view 嘅數目，同相容 view 之間嘅離散度。當資訊唔好嘅時候，仍然有一條範圍較闊但有界嘅候選路線可用。帶符號殘差可以改善一個軟先驗。喺相同候選結構上嘅評估，會量度佢有冇喺譜庫同碎裂分數之外，加添排名資訊。

## 10.6 測試鑑定同遷移

論點 C22。要達到 95% 召回率，需要一個凍結嘅、有標籤嘅 timsTOF panel，同時量度質量資格同實際嘅候選覆蓋。首先喺相同候選預算下，比較現有嘅質量揀選同單一量度校正。要計算截斷前找回咗同流失咗嘅正確答案。然後用相同嘅候選結構，評估碎裂同質素建模。要按加合離子同能量分層，報告 top-60、top-25、top-1、MRR 同運行時間成本。

較舊嘅 R3 集，喺已檢查嘅 manifest 版本入面，冇明確標示為 timsTOF 嘅查詢。另一份包含 156 個 timsTOF 分子身份嘅 manifest，可以確立儀器來源。模型驗證亦要求喺所有適用嘅 checkpoint 中排除。呢個審核係喺一個訓練來源上測試一個量度模型。喺為競賽數據校準呢個設定之前，需要一個獨立來源或者批次嘅測試。

TIMS-Bench 描述 ReFRAME、NIST 同植物加標研究，包括來源處理、容差比較同遷移率數據。佢提供咗一個實驗設計，用原始或者豐富化嘅量度欄位，去研究流失嘅峰、共隔離同校準。呢類實驗室測試問嘅，同 CASMI 入面嘅結構檢索係唔同嘅問題。要事先評估數據來源，同可能出現嘅分子身份重疊。 [R13]

## 10.7 記錄採集嘅質量殘差

呢段代碼將中性單同位素質量同加合離子貢獻結合，校正電子，再除以電荷絕對值。佢嘅帶符號殘差會同一個固定嘅闊或窄容差比較。個案收集器對照有標籤嘅理論離子質量，重新計算 105 個前體離子殘差。示範例子按查詢將呢啲殘差概括為 RMSE。儀器精密度需要喺有記錄嘅條件下做重複量度，同埋一個處理共同校準誤差嘅模型。第 10.4 節用自己嘅 timsTOF 總體同覆蓋率實驗。

```python
        theory = (multiplier * rdMolDescriptors.CalcExactMolWt(mol) + delta - charge * ELECTRON) / abs(charge)
        if math.isfinite(theory) and theory > 0:
            errors.append(1e6 * (measured / theory - 1))
```

[加合離子同質譜 schema](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L931-L1068) · [確切嘅 timsTOF 審核](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/timstof_metrology_20261208/audit.py#L217-L231) · [timsTOF 量度](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/timstof_metrology_20261208/metrology_result.json) · [notebook 入面嘅個案殘差](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/CASMI26_code_review.ipynb)

## 10.8 參考文獻

R7. Meier 等人，Online Parallel Accumulation–Serial Fragmentation with a Novel Trapped Ion Mobility Mass Spectrometer。 [來源](https://pmc.ncbi.nlm.nih.gov/articles/PMC6283298/)

R8. Gabelica 等人，Recommendations for reporting ion mobility mass spectrometry measurements。 [來源](https://doi.org/10.1002/mas.21585)

R9. JCGM，International Vocabulary of Metrology，第 2.13–2.15 同 2.20–2.21 條。 [來源](https://jcgm.bipm.org/vim/en/)

R10. Pang 等人，MetaboAnalystR 4.0，處理嵌合質譜。 [來源](https://www.nature.com/articles/s41467-024-48009-6)

R11. Enveda-180，喺 commit 2fb7a301470d3ead68769e07bdf736749f67182f 嘅校準來源。 [來源](https://raw.githubusercontent.com/enveda/enveda-180/2fb7a301470d3ead68769e07bdf736749f67182f/data_processing/ms_prepper/calibration.py)

R12. NIST，CODATA 2022，電子質量（以原子質量單位計）。 [來源](https://physics.nist.gov/cuu/pdf/JPCRD2022CODATA.pdf)

R13. Rajkumar 等人，TIMS-Bench，數據發佈 v1.0.0。 [來源](https://zenodo.org/records/20816379)


# 11. 個案分析同 Antigravity 改進要點

## 11.1 目的同量度狀態

12 月 8 日，R3DEV 審閱集入面嘅個案逐步處理過，一方面用嚟檢查排名，另一方面作為改進要點嘅來源。Antigravity 喺人手審閱 notebook 入面提出二十個改進要點，由 C1-04 同另外四個詳細個案出發：C1-03、C2-02、C3-06 同 C3-12。Codex 為嗰四個個案，以及按分類學類別劃分嘅 30 個額外個案，做咗名次診斷。本章記錄呢啲要點入面，邊啲已量度，邊啲只係診斷，邊啲仍然係設計。參考名次係一個評估欄位：即係喺某個階段之後，有標籤嘅指標分子身份所處嘅位置，按個案、候選池版本、階段、模型 SHA、分子身份政策同執行逐項記錄。標籤從來唔係排名決策嘅輸入。名次大於 25 會保留，但係計作 RR25 = 0。

論點 C23。喺 Antigravity 嘅二十個要點入面，截至 12 月 8 日，只有譜庫對 T2 同擴展候選結構嘅差距 (要點 5) 量度到名次增益。喺 R3TRAIN 上訓練、凍結咗嘅 C104 名次互換，將 750 個 R3DEV 視圖嘅 MRR@25 由 0.5068 提升到 0.5283，top-1 由 0.4067 提升到 0.44。即係多咗 25 個正確嘅首位結果，而且冇任何個案轉差；差異嘅配對 95% 區間由 0.0126 到 0.0321。要點 14 同 spec 加權 N1 已經喺預先登記下測試過，並且唔建議採用。其餘要點係設計、診斷或者基礎設施，冇量度到名次增益。

## 11.2 五個個案逐步分析

五個個案 PDF 由訓練質譜一路跟到 SMILES，涵蓋 C1-04、C1-10、C1-01、C2-08 同 C3-04。每個個案都描述咗量度背景、中性質量同搜尋窗口、候選結構路線同來源、E5 分解、重播至 E0 嘅 BIO 重播 (replay)、C104 互換，以及每個階段嘅特徵。每個計算單元格都會對照已儲存嘅分數自我檢查；BIO 重播喺全部五個個案入面都準確重現已儲存嘅 E0。Codex 之後用 Antigravity 狀態同 11.6 嘅質量診斷擴展咗個 PDF。

| 個案 | 原因 | 結果 |
| --- | --- | --- |
| C1-04 (第 1 類，E0 名次 2) | 生成嘅同分異構體 k500 (擴展同 T2，冇譜庫配對) 排喺正確答案 k350 之上，後者係唯一嘅直接配對 (dmax 0.557)；兩者分子式都係 C52H80O24，所以 ppm 誤差相同 | C104 互換：名次 1 |
| C1-10 (第 1 類，E0 名次 1) | 直接譜庫配對 (dmax 0.997) | 維持喺名次 1 |
| C1-01 (第 1 類，唔喺候選池入面) | 四個採集入面有三個係標稱 QQ 前體離子；質量中位數偏差 −220.397 ppm | 質量診斷 −0.101 ppm；名次未重新量度 |
| C2-08 (第 2 類，E0 名次 2) | 五個排名模型入面有四個揀中正確答案；pop_e1 (9.00 對 13.85) 令同分異構體領先 | 阻尼唔建議 (11.5) |
| C3-04 (第 3 類，E0 名次 7) | TG 位置異構體，質譜證據相同；第 3 類正確答案嘅 COCONUT flag 按設計設為 0 | spec 加權唔建議 (11.5) |

有兩個細節喺下面嘅要點入面反覆出現。喺 C1-04 入面，熵特徵 emax 係 0，因為每個採集只會為最好嘅 32 行譜庫行計算熵 (ENT_ROWS = 32)。呢個通道本身係運作正常嘅：C1-10 嘅 emax 去到 1.0。喺 C3-04 入面，sn-2 強度規則所需嘅兩個 DAG 離子都存在，喺 Orbitrap 上比例係 2.3，喺離子阱上係 1.1。嗰條規則未曾構建。

## 11.3 Codex 同 Antigravity 嘅額外個案

Codex 為 Antigravity 建議入面另外四個個案做咗名次診斷。質量、E5、E0 同 E1U 嘅名次來自歷史個案收據。新計算嘅係每個專家嘅 E5 項、BIO 項、譜庫佐證 (witness) 同 C104 決定。

| 個案 | 名次 質量 / E5 / E0 / E1U / C104 | 原因 |
| --- | --- | --- |
| C1-03 (第 1 類，真菌) | 15 / 1 / 1 / 1 / 1 | 直接 MoNA 配對，cosine 0.980，遠高於 0.70 嘅界線 |
| C2-02 (第 2 類，細菌) | 40 / 1 / 1 / 1 / 1 | 冇直接配對；由結構特徵、分子指紋同碎片一致性決定 |
| C3-06 (第 3 類，未確定) | 每個階段都缺席 | 三個 QQ 採集喺 231.000000 m/z (−426.853 ppm)，令搜尋窗口偏離咗正確答案；用四捨五入窗口會將候選結構數目由 15 增加到 954 |
| C3-12 (第 3 類，植物) | 152 / 3 / 2 / 2 / 2 | BIO 將正確答案由 3 提升到 2；pluskal 配對 (cosine 0.662) 屬於 k526 |

Codex 亦為第 2 類同第 3 類做咗 30 個名次診斷：每類有五個只有真菌註釋嘅個案、五個只有植物註釋嘅個案，同五個冇明確註釋嘅個案。揀選係喺讀取名次之前做嘅，根據 key 嘅 hash 確定性噉進行，並且優先揀有歷史名次收據嘅視圖。事先已經排除 58 個視圖 (29 個 key)，因為佢哋嘅來源結構同基準 key 喺固定咗嘅指標下唔一致；呢啲視圖有記錄，但冇修復。分類係目錄註釋，並唔能夠證明實際量度嘅係邊種生物。

| 類別同分類 | N | 候選池召回率 (pool recall) | Top-1 | Top-25 | MRR@25 |
| --- | --- | --- | --- | --- | --- |
| 第 2 類，真菌 | 5 | 1.00 | 0.80 | 1.00 | 0.9000 |
| 第 2 類，植物 | 5 | 0.80 | 0.40 | 0.80 | 0.5400 |
| 第 2 類，不明確 | 5 | 1.00 | 0.80 | 1.00 | 0.8667 |
| 第 3 類，真菌 | 5 | 1.00 | 0.00 | 0.80 | 0.3067 |
| 第 3 類，植物 | 5 | 1.00 | 0.00 | 0.60 | 0.0976 |
| 第 3 類，不明確 | 5 | 1.00 | 0.20 | 1.00 | 0.3579 |

每格只有五個個案，所以呢啲只係描述性嘅歷史 E0 數值，唔係比賽分佈嘅估計。有植物註釋嘅第 3 類得分最低：五個候選池入面都有正確答案，但係五個入面只有三個去到 top 25，而且從來冇去到名次 1。

Antigravity 喺三個人手審閱 notebook (v2、v3 同 v4) 同一份二十個個案嘅報告入面逐個處理咗呢啲個案。三個 notebook 都包含相同嘅 45 個審閱個案。v2 加入咗 C1-04 嘅分析同十項修正，v3 加入咗五個詳細個案嘅二十個要點，v4 加入咗另外二十個要點 (#21–#40)。報告跟住嗰五個個案，加上十五個喺 E0 同 E1U 唔係名次 1 或者落喺候選池以外嘅個案。呢十五個個案冇記錄揀選規則；另外五個符合相同準則嘅個案 (C1-14、C2-15、C3-03、C3-07 同 C3-13) 缺失。報告為每個個案提供一個逆向剝離 (inverse peel) 同本地 Qwen 模型嘅評論，但 V4 規則並唔依賴嗰啲評論。

呢啲 notebook 同報告用標籤做輸入：真實名次、正確答案嘅特徵、有標籤嘅質量殘差，以及正確答案係咪喺候選池入面。所以佢哋嘅 V3 同 V4 數值係反事實 (counterfactual)，報告本身亦係噉講，並唔係模型量度。此外，v3 同 v4 嘅矩陣單元格冇已儲存嘅輸出。本章唔採用呢啲數值。喺 Codex 嘅名次診斷同 11.5 嘅測試入面，標籤只用嚟讀出名次。

## 11.4 Antigravity 嘅二十個要點

表入面每個要點嘅量度狀態，取自 Codex 更新後嘅五個個案 PDF。喺呢度，「已量度」係指喺 R3DEV 上用凍結咗嘅模型做嘅預先登記比較。所以 11.3 入面嘅 V3 同 V4 數值唔算量度。

| 要點同建議 | 12 月 8 日嘅狀態 |
| --- | --- |
| 1. float64 質量 | 已喺 node2 計算新嘅質量診斷；候選結構質量表未有重建。 |
| 2. 精度加權質量 | 新診斷由已量度嘅前體離子、加合離子同儀器得出；sigma 係聲明咗嘅先驗，並非學習得嚟。 |
| 3. 物理打破平手規則 (tie-break) | 屬設計，未有已量度嘅名次增益；分子式相同嘅同分異構體有相同嘅精確質量。 |
| 4. 還原真實嘅熵 | 未量度；0.5 乘 dmax 唔係熵，亦唔會用嚟做修復。 |
| 5. T2 同譜庫之間嘅差距 (margin) | 已量度嘅 C104 互換：C1-04 由名次 2 去到 1，凍結模型 87e7d0fa。另一個建議嘅守門檢查 (guard) 未獲證實。 |
| 6. 按加合離子同 CE 劃分嘅碎片 | 已有特徵同設計；新嘅校準同增益未量度。 |
| 7. 分開嘅極性特徵 | 研究路線；呢五個個案冇新嘅決賽方案量度。 |
| 8. 喺名次 1 同 2 鎖定 E1U | 一般唔建議：佢可能會將 C2-08 同 C3-04 鎖定喺錯誤嘅領先者。 |
| 9. BIO 乘以未確認嘅 T2 | 新嘅權重選擇未經驗證；唔好使用由標籤驅動嘅加分。 |
| 10. SHA 讀回同副本 | 基礎設施，冇 MRR 增益；呢次更新有自己嘅 hash 同讀回收據。 |
| 11. QQ 嘅第二個窗口 | 喺 C1-01 偵測到 QQ 前體離子；完整嘅新候選結構生成未有執行。 |
| 12. 每個採集嘅離群值 | C1-01：對照準確嘅 QFT 錨點，排除咗三個標稱 QQ 量度；屬診斷，未量度到候選池嘅回收。 |
| 13. 細緻嘅 dmax 鎖定 | 現有嘅 C104 政策用 0.70；建議嘅 0.80 至 0.85 係另一個未經驗證嘅政策。 |
| 14. 每個同分異構體組嘅 pop 阻尼 | 喺而家嘅凍結版本入面被否決：每個測試過嘅 λ 都會降低 R3TRAIN 上嘅類別平均。 |
| 15. 更闊嘅準備截斷 | 屬設計；C1-01 喺原始 panel 入面已經缺失，所以呢個唔會修復佢嘅質量過濾器。 |
| 16. RDA、區域同 sn-2 特徵 | 候選診斷；暫時未有經訓練或經驗證嘅名次改進。 |
| 17. 更強嘅 logP 同 TPSA 先驗 | 特徵已存在；更強嘅權重選擇未經驗證。 |
| 18. 保留原始 UltraMS 通道 | 將來嘅執行需要；佢唔會恢復歷史上缺失嘅通道。 |
| 19. 重新加權 top 50 至 100 | 新 bundle 暫時未有完整嘅 T4 運行時間同分數量度。 |
| 20. 自適應類似物加權 | 屬設計；校準同類別效應未量度。 |

## 11.5 要點 14 同 N1 嘅預先登記測試

論點 C24。喺同分異構體組內針對性阻尼文獻記錄先驗 pop_e1 (要點 14)，以及喺冇譜庫配對嘅視圖入面加重 spec 模型嘅權重 (N1)，都冇改善排名。呢個測試喺第一個數字出現之前已經登記，喺 R3TRAIN 上揀參數，並且只讀咗 R3DEV 一次。

Kaggle CPU kernel 由已儲存嘅 z 分數重新計算 E5，並且準確套用 BIO 重播。V0 重現已儲存嘅 E5 同 E0；最大差異係 8.9e-16。只有冇任何類別比 V0 低過 0.005 嘅網格點先算數。

| R3TRAIN 上嘅變體 (A 同 B 顯示同 V0 嘅差異) | 第 1 類 | 第 2 類 | 第 3 類 | 類別平均 |
| --- | --- | --- | --- | --- |
| V0 | 0.7851 | 0.6611 | 0.3429 | 0.5964 |
| A：同分異構體組內阻尼，λ 由 0.75 到 0 | +0.0018 to −0.0259 | −0.0024 to −0.0496 | −0.0114 to −0.0690 | 0.5923 to 0.5482 |
| B：冇譜庫配對嘅 spec 加權，α 由 0.25 到 1 | −0.0060 to −0.0345 | −0.0163 to −0.1060 | +0.0174 to +0.0618 | 0.5947 to 0.5701 |

冇網格點合資格，所以只喺 R3DEV 上讀咗 V0：第 1、2、3 類分別係 0.7323、0.5973 同 0.3036，平均 0.5444。描述性噉睇，喺 R3DEV 或者 FRESHDEV 上都冇網格點去到 V0 + 0.005。所以喺同分異構體組內，先驗帶有信號；C2-08 係少數個案。B 喺第 3 類嘅增益，部分來自 harness 選擇 HX-00b，佢將第 3 類正確答案嘅 COCONUT flag 設為 0。

```python
def e5_variant(x, lam=None, alpha=None):
    # exact shift on the stored _e5, so V0 is bit-identical to the stored input of add_m1
    s = x['_e5'].copy()
    if lam is not None:
        s = s + .15 * (iso_pop(x, lam) - x['pop_e1'])
    if alpha is not None and x['grp_dmax_max'][0] < .5:
        s = s + sum((alpha * (WS[k] - W0[k])) * x['_z' + k] for k in W0)
    return s
```

[測試代碼](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/build_kernel.py#L134-L141) · [預先登記](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/PREREG.md) · [結果](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/RESULT.md) · [結果 (JSON)](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/result_v1.json) · [C104 量度](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/c6fc74a0d103949ed0022dac89676ff4d6b595a9/experiments/c104_context_ranking_20261208/ranking_report.json) · [每個要點嘅狀態](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/84d2373ecddb511dd953ff87f746fb326231659c/experiments/five_case_antigravity_update_20261208/build_update.py#L58-L79)

## 11.6 無標籤嘅質量診斷

論點 C25。新嘅質量診斷只係恢復咗 C1-01 嘅窗口相容性：質量估計嘅偏差由 −220.397 ppm 跌到 −0.101 ppm。候選結構生成同排名都冇重新執行；新嘅候選池召回率或者名次要等呢啲步驟完成之後先有。

Codex 喺 node2 CPU 上運行呢個診斷，只用已量度嘅前體離子 m/z、加合離子、儀器同來源行；輸入入面冇標籤、SMILES 或者理論質量。每個儀器家族都有聲明咗嘅精度先驗：FT 係 1.5 ppm，QTOF 係 6，timsTOF 係 5，QQ 同離子阱係 250，未知係 10。方差由離子傳遞到中性質量，而 50 ppm 內嘅加權中位數用作錨點。喺 C1-01 入面，呢個做法剔走三個整數 m/z 嘅 QQ 量度，以對照嗰一個準確嘅 FT 量度。對於 C1-04，偏差由 −0.391 跌到 −0.025 ppm，但係 k350 同 k500 分子式相同，所以佢哋嘅次序冇變。C3-06 顯示同 C1-01 一樣嘅 QQ 模式 (11.3)。[質量診斷](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/84d2373ecddb511dd953ff87f746fb326231659c/experiments/five_case_antigravity_update_20261208/mass_diagnostic.py) · [質量收據](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/84d2373ecddb511dd953ff87f746fb326231659c/experiments/five_case_antigravity_update_20261208/mass_receipt.json)

## 11.7 針對 C1-01 類個案嘅二十項建議

好似 C1-01 同 C3-06 噉嘅個案，要先有候選結構覆蓋，之後先需要更好嘅排名。Codex 為此擬定咗二十項研究建議 (R01–R20)。佢哋係建議，並唔係已實施或者已量度嘅增益。優先級 P0 先恢復候選結構覆蓋，P1 屬於下一個模型週期，P2 係生成研究。化學類別、產生生物同基準第 1/2/3 類仍然係各自獨立嘅預測。C1-01 嘅正確答案係藥物；R18 避免噉樣嘅結構只因為缺少天然來源而被排除。

| 建議 | 目標 | 優先級同指標 |
| --- | --- | --- |
| R01 偵測標稱前體離子 | 認出好似 247.0000 噉嘅 QQ 數值並唔係準確嘅質量量度 | P0；粗略量度嘅查詢嘅召回率 (recall) |
| R02 為質量不確定性建模 | 將粗略量度當作機率區間，而唔係精確嘅一點 | P0；候選池召回率對比候選結構數量 |
| R03 穩健嘅精度加權 | 令準確嘅 QFT 量度按佢嘅精度加權 | P0；質量 MAE 同候選池召回率 |
| R04 識別相關掃描 | 唔好將重複掃描當作獨立證據 | P0；校正重複之後嘅召回率 |
| R05 每個採集各自嘅候選窗口 | 合併來自各個獨立採集嘅候選結構，並記錄每條路線嘅來源 | P0；分開報告聯集召回率同選擇召回率 |
| R06 加合離子同同位素假設 | 量度互相矛盾時，測試其他嘅離子歸屬 | P1；top-k 入面有正確嘅加合離子或者同位素 |
| R07 學習儀器校準 | 只喺訓練 fold 上估計質量偏差同離散度 | P1；OOF 質量誤差同召回率差異 |
| R08 碎片優先搜尋 | 前體離子過濾器唔可靠嘅時候，開啟第二條譜庫路線 | P0；回收召回率同誤配率 |
| R09 聯合預測分子式同加合離子 | 用自己嘅評分器，以 [MIST-CF](https://doi.org/10.1021/acs.jcim.3c01082) 為藍本，為多個假設排名 | P1；分子式喺 top-1 同 top-k 嘅表現、候選池召回率 |
| R10 使用同位素證據 | 用 MS1 包絡 (envelope) 測試分子式，好似 [SIRIUS](https://v6.docs.sirius-ms.io/methods-background/) 噉 | P1；有同冇 MS1 嘅分子式召回率 |
| R11 碎片分子式同中性丟失 | 用元素守恆降低不可能嘅結構嘅權重 | P1；top-25 嘅增益同錯誤排除 |
| R12 分層預測化學類別 | 好似 [CANOPUS](https://www.nature.com/articles/s41587-020-0740-8) 噉，帶不確定性噉識別胺類同碸類等類別 | P1；macro-AUPRC 同每個類別嘅校準 |
| R13 分子指紋引導嘅檢索 | 喺多個合理嘅分子式入面，搜尋預測到嘅子結構 | P1；recall@100 同最終 top-25 |
| R14 局部圖編輯 | 喺質量、元素同價態限制下，受控噉修改類似物 | P2；每個計算秒數嘅新正確結構 |
| R15 分子式引導嘅 SMILES 生成 | 以 [MSNovelist](https://www.nature.com/articles/s41592-022-01486-3) 為藍本嘅自家解碼器 | P2；有效性、分子式一致性同生成召回率 |
| R16 分子式引導嘅圖擴散 | 以 [DiffMS](https://arxiv.org/abs/2502.09571) 為藍本嘅生成器，喺相同計算預算下比較 | P2；每個 GPU 秒數嘅生成召回率 |
| R17 正向 MS/MS 檢查 | 用以 [ICEBERG](https://doi.org/10.1021/acs.analchem.3c04654) 為藍本嘅碎裂預測器，測試生成嘅結構 | P2；喺固定候選預算下，top-25 同 MRR 嘅增益 |
| R18 用非天然產物訓練得更好 | 包括藥物同合成化合物；缺少 BIO 註釋並唔係排除嘅理由 | P1；每個來源同領域組別嘅 MRR |
| R19 用真實嘅量度誤差訓練 | 喺分隔開嘅訓練分子身份上，模擬 QQ 四捨五入、加合離子錯誤、質量漂移同掃描重複 | P1；喺事先凍結嘅擾動隊列上嘅回收 |
| R20 不確定性驅動嘅回收級聯 | 喺時間預算內，部署額外窗口、分子式搜尋或者生成 | P1；每個時間預算下嘅召回率同 MRR |

## 11.8 Antigravity 決賽方案同下一步

Antigravity 用同一套共用代碼庫構建咗兩個決賽方案：Finalist-1-Safe-060 只用主辦方容許嘅來源同自己嘅神經 ensemble，Finalist-2-RiskOn-RC9-10 額外使用外部 checkpoint 同 vt0。喺嗰次個案評審嘅截點，兩個都未有排行榜 (leaderboard) 分數。之後嘅正式結果見最後一章。Finalist-1 第一次喺 Kaggle 嘅執行 (v1) 喺階段 3、218 s 之後停咗：一個冇用過嘅頂層 import (shadow_prune_cascade) 經 catboost 載入咗 pandas，ZeroPandas 守門檢查 (guard) 將佢攔截。階段 0 至 2 成功。Finalist-2 當時仲未喺 Kaggle 啟動。

Antigravity 嘅本地 v2 只喺階段 8 先載入嗰個模組，而且只喺嗰個階段有權重時先載入。佢亦加入咗 L2_tims 階段 8b、一個 timsTOF 漂移校正，以及跨譜庫同逆向剝離嘅共識。根據 Antigravity，漂移校正令 FRESHDEV 上命中結果嘅 m/z RMSE 降低 22.5 %；呢點喺此處未經驗證。對 12 月 8 日 21:46 UTC 重建嘅本地 notebook 做嘅初步審閱，冇發現使用標籤、冇將 0.5·dmax 當作熵、冇 pop 阻尼，亦冇 N1。已量度嘅 C104 排名模型仲未包括喺內：呢啲 notebook 用嘅係手動設定、未量度嘅守門檢查 (guard)。

下一步：Codex 已宣佈會用凍結咗嘅 C104 排名模型重播嗰 45 個審閱個案，推理時唔用標籤，並且交付 import 修正同二十個要點嘅 adapter。只有已量度嘅改進先會放入決賽方案；要點 14 同 N1 唔會放入。至於 C1-01 同 C3-06 嘅候選結構覆蓋，R01–R05 同 R08 係第一步。


# 12. Safe、RiskOn 同分子分類嘅最新證據

## 12.1 正式分數同可重做嘅比較

論點 C26。2026 年 12 月 10 日用已認證嘅 Kaggle 帳戶讀返提交結果，將自家 Safe 同 RiskOn 方案，同有註明來源、重現公開流程嘅 Track B 分開。下表揀咗一啲已完成嘅提交。分數係公開 MRR@25。成套方案之間嘅分差，無法單獨量度某一個部件嘅作用。

| 方案 | 提交編號 | 公開 MRR@25 |
| --- | --- | --- |
| V39cb-Safe-PopW | 59636882 | 0.385 |
| Finalist-1-Safe-060 | 59573514 | 0.382 |
| Finalist-2-RiskOn-RC9-10 | 59576145 | 0.377 |
| Finalist-1-Safe-L2Lead | 59597225 | 0.179 |
| TB-base-kozykappa-repro | 59513297 | 0.527 |
| TB-531-sanpier-repro | 59537462 | 0.531 |
| TB-531-fix-extlib | 59546601 | 0.531 |

### 12.1b 截止之後嘅私測分數（2026 年 12 月 15 日補上）

論點 C30。比賽喺 2026 年 12 月 14 日 23:59 UTC 截止。12 月 15 日用已認證帳戶讀返嘅結果，除咗公開分數之外仲有私測分數。上面嗰張公開表維持原狀，代表 12 月 10 日嗰陣嘅情況。

| 方案 | 提交編號 | 公開 | 私測 | 私測 − 公開 |
| --- | --- | ---: | ---: | ---: |
| V39cb-Safe-PopW | 59636882 | 0.385 | 0.327 | −0.058 |
| Finalist-2-RiskOn-RC9-10 | 59576145 | 0.377 | 0.331 | −0.046 |
| TB-531-fix-extlib | 59546601 | 0.531 | 0.364 | −0.167 |
| dj_slag v5 SAFE | 59882412 | 0.379 | 0.332 | −0.047 |
| dj_slag v5 RiskOn v2（計分） | 59882417 | 0.381 | 0.340 | −0.041 |
| dj_slag CAS9-2.5M JEV PyCaret | 59886751 | 0.377 | 0.329 | −0.048 |

Safe-PopW 同 RiskOn-RC9-10 嘅次序掉轉咗：公開時 Safe 領先 0.008，私測反而落後 0.004。Track B 對 Safe-PopW 嘅領先幅度由 0.146 收窄到 0.037。兩個 v5 提交嘅次序無變。呢啲分差並唔證明任何因由；無咗逐個分子配對嘅結果，就無辦法斷定呢啲差距嘅不確定性。

按顯示精度，Safe-PopW 追平自家路線嘅最高紀錄。Track B 重現公開方案組合，攞到更高嘅分數。按顯示精度，ExtLib 加合離子修正比 TB-531-sanpier-repro 冇可見增幅。修正可以有效，但公開排名改變嘅個案數可能不足以推高顯示分數。RiskOn-L2PC 通過輸出檢查，喺今次讀返嘅紀錄入面未有分數。NoL2 方案 V39cm 同 V39cn 有建置憑證。共用候選面板嘅開發重播係 0.48706 對 0.49109。佢哋喺重播之後改名，要透過預先登記入面記錄嘅純標籤修改追溯改名後嘅版本。今次紀錄入面兩個版本都未有正式分數。

按顯示精度，Safe-PopW 追平自家路線嘅最高紀錄。Track B 重現公開方案組合，攞到更高嘅分數。按顯示精度，ExtLib 加合離子修正比 TB-531-sanpier-repro 冇可見增幅。修正可以有效，但公開排名改變嘅個案數可能不足以推高顯示分數。RiskOn-L2PC 通過輸出檢查，喺今次讀返嘅紀錄入面未有分數。NoL2 方案 V39cm 同 V39cn 有建置憑證。共用候選面板嘅開發重播係 0.48706 對 0.49109。佢哋喺重播之後改名，要透過預先登記入面記錄嘅純標籤修改追溯改名後嘅版本。今次紀錄入面兩個版本都未有正式分數。

## 12.2 L2 預測點解出錯

論點 C27。Safe-L2Lead 由 0.382 跌到 0.179，喺公開分割嘅 MRR 少咗 0.203。呢次比較用 L2 決定第 1 位。極高嘅換位門檻保住咗原先指定嘅首選，結果係較弱嘅排序被鎖住。原先約 0.49 嘅開發估算用咗同正式運行唔同分布嘅參考答案同干擾候選。舊計算將 LockOnly 探針嘅 0.120 當成查詢比例。呢個數係倒數名次匯總之後嘅貢獻。淨靠呢個探針，無法知道有幾多查詢被鎖住，亦無法確定鎖定以外嘅排名表現。

配對重播以 239 個獨有身份嘅 596 個 R3DEV 視圖評分，各方案用同一批候選鍵。單用 E5 係 0.44523，單用 L2 係 0.14710，E5 保持第 1 位而 L2 排其餘名次係 0.39193。同 E5 比，L2 新增 13 個正確首位，但失去 174 個。呢個比較固定咗候選池。用過嚟揀 checkpoint 嘅 folds，同欠缺有代表性嘅 timsTOF 確認組別，都限制結果可唔可以轉用。喺現有集成移除一個較弱嘅加權訊號，同交畀佢決定第 1 位，係兩種唔同改動。NoL2 重播測試移除同佢嘅後續影響，呢度嘅重播測試替換。

## 12.3 邊度失去候選、邊度跌排名，同需要咩數據

論點 C28。用同一套身份同特徵規格，比較凍結嘅基準同改版。記錄參考答案喺中性質量換算、原始候選聯集、預選、評分合併、按評分鍵去重，同提交 top-25 之後仲喺唔喺度。如果離子形式配錯或者過早截斷，令目錄入面已有嘅結構消失，就先修正檢索或者篩選，再重新訓練。完整立體結構同佢嘅證據分開保存，輸出先按比賽鍵去重。按評分器同查詢記低缺失特徵。連接關係層級嘅分數可以支持一組結構，組內嘅立體異構體仍然可能未確定。

需要嘅數據視乎邊一步出錯。如果清點證實篩選前已經冇嗰個結構，就需要外部結構資源，或者獨立驗證過嘅生成結構。如果參考答案仍然喺度但排名偏低，就優先用儀器匹配嘅標準品質譜，同加合離子、極性、碰撞能量及批次資料。由實際候選池抽負例，尤其係等質量或同分子式嘅異構體。配對來源同知名度分層，避免排名模型將目錄出現頻率當捷徑。只用訓練或校準物身份擬合質量校準，再喺分開嘅採集同批次測試。立體化學有歧義就保留不確定性，有獨立立體化學證據先用返嗰啲證據。

## 12.4 500 個個案嘅紀錄支持咩

論點 C29。現有紀錄有 500 個唔同評分鍵，包括 262 個 R3DEV 同 238 個 R3TRAIN 個案。第 1、2 同 3 類分別有 125、175 同 200 個個案，合共有 1,658 行候選證據。當中冇受保護 holdout 個案。呢份紀錄提供參考答案同來源，方便做配對錯誤診斷。要估計泛化能力，就要用正式運行設定重新產生候選，R3TRAIN 結果同 DEV 匯總分開，並且按身份分組排除訓練暴露，喺 R3TRAIN 用 OOF 預測評估學習組件。報告首次丟失嘅步驟、命中後名次、各類 MRR@25 同身份層級配對區間。呢份紀錄早過針對呢批個案嘅全新完整 Safe/RiskOn 測試。

## 12.5 分類研究實際量度咩

論點 C30。G27 按規則次序，由已知結構分派標籤。S27 用 9 個範疇同 3 個 CASMI 類別交叉分層。結構層級有 27 個根同 100,000 個葉節點。只有當質譜分類器可以泛化到未見過嘅身份而且不確定性已校準，呢個層級先可以提供候選家族先驗。硬分類門檻有可能喺質譜排名之前剪走正確分支。

另一項 Cat27 分析入面，14,500 個獲選身份全部已經屬於結構集合。用真實結構同真實類別做輸入，312 個個案只配對到一個葉節點，當中 249 個配對到正確葉節點。唯一配對率係 2.15%。全部個案入面正確而唯一嘅配對率係 1.72%。唯一配對入面嘅條件準確率係 79.8%。呢幾個數字用咗唔同分母，描述嘅係由結構出發嘅流程。只睇所選通道嘅回顧 G27 分析，有 71 筆紀錄，其中 35 筆有分類標籤，分布喺 14 類。因為仲有 36 筆未配對，類別平均只適用於已配對嗰部分。質譜路由表現同提交增益仍有待驗證。配對結果同個案分派保留喺內部評審資料。

## 12.6 更高分數要滿足嘅條件

論點 C31。喺同一批查詢量度 recall@25 同命中個案嘅平均倒數名次。兩者相乘就係 MRR@25。如果 recall@25 係 95%，攞到 0.70 要約 0.737 嘅條件平均倒數名次，攞到 0.80 就要約 0.842。原始候選聯集嘅 recall 即使有 95%，都仍然會喺預選同最後排名入面出現流失。先凍結排名模型，測試候選恢復。之後固定聯集，用依賴加合離子嘅碎裂證據、同分子式負例同獨立質譜測試排名。兩個實驗都做完先量度交互作用。聯合方案要喺未使用嘅身份上評估，運行時間分開匯報。每類嘅目標需要評估集合已知嘅類別分層。

```python
def mrr_decomposition(ranks, k=25):
    hits = [1 / rank for rank in ranks if rank is not None and 1 <= rank <= k]
    recall = len(hits) / len(ranks)
    conditional_rr = sum(hits) / len(hits) if hits else None
    return recall, conditional_rr, sum(hits) / len(ranks)
```

[CASMI 官方評估](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/overview/evaluation) · [Safe-L2Lead 憑證](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/dcf255e69dfa054fb16ff84361bb8c1d51b5679d/reports/official_submission/finalist-1-safe-l2lead/v1_request_receipt.json) · [NoL2 預先登記同改名](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/experiments/weaklinks_20261210/PREREG_V39CH_V39CI_NOL2.md) · [Track B 建置來源](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/experiments/trackb_sanpier_20261207/PREREG_TRACKB.md)

## 12.7 AlphaFill 同缺失參考答案嘅審核

論點 C32。AlphaFill 會由相關結構轉移配體姿態。CASMI 審核用咗佢嘅配體字典同化學組件參考圖。呢項審核冇用蛋白質座標推斷配體身份，亦冇驗證新嘅平衡姿態。喺 455 個個案嘅重播入面，已存檔嘅 E0 候選池包含 379 個正確評分鍵，漏咗 76 個。AlphaFill 字典匹配到 28 個參考評分鍵同 8 條完整立體化學參考 SMILES。按實測質量篩選之後剩返 22 個參考鍵。單用 AlphaFill 候選，按質量排有 20 份名單嘅參考答案排第一，按理論碎片排亦有 20 份。呢啲係各自短名單入面嘅計數。只新增候選後，聯集仍然得 379 個正確鍵。今次審核加入立體化學之後，補返嘅缺失參考答案係零，76 個之中一個都冇搵返。回顧缺失個案，有 20 個搵到相同骨架。共用骨架提供搜尋方向，仲未足以確認正確結構。之後應該喺同一批 76 個個案測試其他候選來源實際補返幾多個，並分開報告完整結構驗證。 [AlphaFill](https://doi.org/10.1038/s41592-022-01685-y)
