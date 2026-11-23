# 組員複核指南（issue #19）

這個專題的實作大量使用 AI 協助。繳交前，每位組員需要親手複核一部分內容，並透過 pull request 留下紀錄。
這份文件說明要檢查什麼、怎麼檢查、怎麼記錄。每一項大約 30 到 60 分鐘。

## 0. 準備

```bash
git clone --recurse-submodules https://github.com/yuchengshen931122-creator/st2026-final-group33.git
cd st2026-final-group33
python -m venv .venv
.venv\Scripts\activate            # macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest tests -q         # 應該是 855 passed, 66 xfailed
```

repo 是私有的，請先請組長把你的 GitHub 帳號加為 collaborator。
先讀 `report/Group33_final_report.pdf` 的摘要和第 4 節，再看下面的任務。

## 1. 謝宜宸：量測與等價 mutant（提案分工：baseline、mutation 分析、CI）

1. 重跑交叉驗證，確認我們的平行執行器和 mutmut 原生指令判定一致（約 10 分鐘）：
   `python -m pipeline.crosscheck`，三個模組都要顯示 `identical: True`。
2. 重跑殺傷矩陣：`python -m pipeline.killmatrix`，結尾應該是 `69/119 survivors killed`。
3. 複核等價 mutant。打開 `docs/survivor-triage.json`，33 個 `equivalent` 每個都有理由。
   至少挑 10 個，讀 `results/mutation/baseline/<模組>.json` 裡對應的 diff，判斷理由成不成立。
   懷疑某個不是等價時，找一個輸入實際比較：
   `python -m pipeline.probe url:86.1 "url('http://u:p@example.com/')"`
4. 特別看 10 個 `marker-only`（`domain:20.0` 到 `20.9`）：模型說等價，我們判定不等價。
   執行 `python -m pipeline.probe domain:20.0 "domain('example.xxcomxx', consider_tld=True)"` 確認。

## 2. 曾彥熹：測試策略、finding、LLM 測試審查（提案分工：策略文件、EP/BVA 測試、upstream）

1. 執行 `python -m pipeline.findings`，然後讀 `docs/findings.md`。21 個 finding 每個都有標準條文。
   至少查證 8 個（建議 F-04、F-07、F-08、F-09、F-10、F-13、F-16、F-19）：
   打開 RFC 原文（rfc-editor.org）對照引用的章節，確認「規格要求」那一欄沒有寫錯。
   判斷 `defect` / `deviation` 的分類是否合理，不同意就改 `docs/findings.json`。
2. 讀 `llm/REVIEW.md`。13 個被退回的測試全部要看，確認退回理由成立；
   另外從 57 個接受的測試（`tests/llm/`）抽 10 個，確認斷言符合文件或 RFC。
   要改判定時，修改 `llm/review_decisions.py`，再執行：
   `python llm/review_decisions.py && python -m pipeline.llm_assemble --run opus-5-5`
3. 抽查測試策略：`docs/strategy/` 任選兩個模組，確認等價類別和邊界值表格跟 `tests/spec/` 裡的測試 id 對得上。

## 3. 三個人一起

1. 改寫報告的 6.2 節（`report/report.md` 裡的 "Division of work"），如實寫出每個人實際做了什麼。
2. 複核完成後，把 `llm/review_decisions.py`、`docs/survivor-triage.json` 開頭的
   「team sign-off pending」改成實際複核的人和日期。
3. 重建報告和簡報（需要 Windows 和 Edge）：
   `python -m pipeline.evaluate && python -m pipeline.llm_stats --run opus-5-5`
   `python report/figures.py && python report/build_report.py`
4. 排練簡報（`slides/Group33_final_presentation.pptx`，每張的備忘稿有中文講稿）和 demo：
   `python demo/demo.py`

## 怎麼記錄

每一項任務開一個分支和一個 pull request，說明你檢查了哪些項目、結果如何、改了什麼，
並在 PR 描述寫 `Part of #19`。即使沒有發現問題，也請把「檢查了哪幾項、都成立」寫進
`docs/signoff.md`（新增這個檔案）再開 PR，這樣提交紀錄才看得到你的複核。
CI 通過後由另一位組員按 Approve 再合併。
