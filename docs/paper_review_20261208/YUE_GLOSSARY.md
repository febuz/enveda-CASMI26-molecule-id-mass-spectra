# Cantonese (yue) translation brief for the CASMI26 review paper

Register: written Cantonese for a Hong Kong technical reader, Traditional characters (嘅、係、唔、咗、喺、佢哋、而家、噉).
Keep sentences short and plain. Keep established technical terms and code identifiers in English where a Hong Kong
data scientist would (MRR@25, top-1, top-25, recall, SMILES, InChIKey, timsTOF, QTOF, Orbitrap, LightGBM, GPU, CPU, notebook,
pipeline, bootstrap, ppm, m/z, Da, fold, OOF, leaderboard/LB, Kaggle). Variable and file names stay exactly as written.

## Hard rules (the checker `python3 check_yue.py NN` enforces them)
1. Same file name as the English chapter, in `yue/`. First line is `# ` + translated chapter title (keep the chapter number).
2. Same `## N.M` section numbers, same order; translate the heading text after the number.
3. Every `Claim Cxx` becomes `論點 Cxx` (same order).
4. The single code fence is copied byte for byte (code comments stay English).
5. Every link keeps its URL, in the same order; translate only the label: `[測試代碼](https://...)`.
6. Numbers: every digit string in the English must appear in the Cantonese with the same value and count, in English
   format (decimal point, thousands comma like 3,087). Never add digits the English does not have (no section numbers
   in prose that English lacks, no "第 1 步" if English says "first"). Numbers written as words in English
   ("five cases", "three of the four") become Chinese numerals (五個個案、四個入面有三個). Dates: "8 December 2026" ->
   "2026 年 12 月 8 日" (month digits are ignored by the checker). Keep signs and units: −220.397 ppm, 95.6 %.
7. Keep `[R1]`-style references and every table with the same rows and columns (translate cell text only).
8. Do not add or drop content, caveats or hedges. Do not translate quoted Dutch/English source strings that are code.

## Glossary
| English | Cantonese |
| --- | --- |
| candidate / candidate pool | 候選結構 / 候選池 |
| pool recall | 候選池召回率 (pool recall) |
| rank / ranking / ranker | 名次 / 排名 / 排名模型 |
| reference rank | 參考名次 |
| library / library match | 譜庫 / 譜庫配對 |
| spectrum, spectra | 質譜 |
| precursor | 前體離子 |
| adduct | 加合離子 |
| acquisition | 採集 |
| neutral mass | 中性質量 |
| mass error | 質量誤差 |
| search window | 搜尋窗口 |
| identity | 分子身份 |
| the truth (labelled answer) | 正確答案 |
| label | 標籤 |
| class 1 / 2 / 3 | 第 1 / 2 / 3 類 |
| natural product | 天然產物 |
| fungus / plant / bacterium | 真菌 / 植物 / 細菌 |
| isomer / positional isomer | 同分異構體 / 位置異構體 |
| formula | 分子式 |
| fragment / neutral loss | 碎片 / 中性丟失 |
| fingerprint | 分子指紋 |
| entropy | 熵 |
| prior | 先驗 |
| feature | 特徵 |
| preregistration / preregistered | 預先登記 |
| grid point | 網格點 |
| class mean | 類別平均 |
| confidence interval | 置信區間 |
| measured / not measured | 已量度 / 未量度 |
| claim | 論點 |
| proposal | 建議 |
| drug | 藥物 |
| submission | 提交 |
| finalist | 決賽方案 |
| oracle value | 預知答案嘅數值 (oracle) |
| counterfactual | 反事實 |
| replay | 重播 |
| guard | 守門檢查 (guard) |
