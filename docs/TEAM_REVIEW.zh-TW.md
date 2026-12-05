# 組員複核指南（issue #19）

這個專題的實作大量使用 AI 協助。原本規劃由兩位組員親手做的複核，後來依組長指示改由
兩個獨立的 AI agent（Claude Fable 5.2，不帶先前對話、從標準原文和自己跑的指令重新判斷）
各自負責一位組員的部分。結果在 `docs/review/`：

| 原定負責人 | 範圍 | 審查報告 | 結果 |
|---|---|---|---|
| 謝宜宸（baseline、mutation 分析、CI） | 量測能否重現、執行器會不會判錯、50 個沒殺掉的 mutant 的理由、摘要數字 | `docs/review/mutation-review.md` | 68 項：59 同意、9 不同意 |
| 曾彥熹（策略文件、EP/BVA 測試、upstream） | 21 個 finding、上游回報、70 個 LLM 測試的審查判定、測試設計的可追溯性 | `docs/review/findings-and-llm-review.md` | 120 項：106 同意、11 不同意、3 不確定 |

所有不同意和不確定的項目都已處理，處理方式寫在報告 4.8 節和 `docs/review/summary.json`。

**這是 AI 做的第二意見，不是組員本人的複核。** repo 裡沒有任何東西是以兩位組員的名義提交
或簽核的，報告 6.2、6.3 節也是這樣寫。如果你想親手抽查（建議在上台報告前至少做第 1、2 節
各一項，這樣被問到時答得出來），照下面做，並且**用自己的帳號**開 pull request 記錄。

## 0. 準備

```bash
git clone --recurse-submodules https://github.com/yuchengshen931122-creator/st2026-final-group33.git
cd st2026-final-group33
python -m venv .venv
.venv\Scripts\activate            # macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest tests -q         # 應該是 852 passed, 73 xfailed
```

repo 是私有的，請先請組長把你的 GitHub 帳號加為 collaborator。
先讀 `report/Group33_final_report.pdf` 的摘要、第 4 節（特別是 4.7、4.8）和兩份審查報告的 Summary。

## 1. 量測與等價 mutant

1. 重跑交叉驗證，確認我們的平行執行器和 mutmut 原生指令逐一判定一致（約 10 分鐘）：
   `python -m pipeline.crosscheck`，六個模組都要顯示 `identical: True`。
2. 重跑殺傷矩陣：`python -m pipeline.killmatrix`，結尾應該是 `75/119 survivors killed`。
3. 抽查等價 mutant。打開 `docs/survivor-triage.json`：29 個 `equivalent`、4 個只在新版
   CPython 上等價、10 個 `marker-only`、1 個規格外。挑幾個，讀
   `results/mutation/baseline/<模組>.json` 裡對應的 diff，判斷理由成不成立。
   懷疑某個不是等價時，找一個輸入實際比較：
   `python -m pipeline.probe url:86.1 "url('http://u:p@example.com/')"`
4. 看審查找到、第一輪漏掉的例子，確認你看得懂為什麼：
   `python -m pipeline.probe hostname:40.0 "hostname('[X::1]:80')"`（原始程式正確拒絕、mutant 接受）。

## 2. Finding、上游、LLM 測試審查

1. 執行 `python -m pipeline.findings`，然後讀 `docs/findings.md`。21 個 finding 每個都有標準條文，
   其中 8 個上游已經知道（Upstream 欄）。抽幾個，打開 RFC 原文（rfc-editor.org）對照引用的章節。
2. 讀 `llm/REVIEW.md`。17 個被退回的測試裡，標 (2) 的 4 個是第二次審查才退回的，
   看懂它們為什麼錯（都是把函式庫現在的行為當成標準）。
3. **上游的狀態。** 我們 11/21 送出的三組 issue / PR 都跟上游既有的重複，其中兩個 PR 有瑕疵；
   11/24 已經由組長同意後關閉並留言說明（`docs/upstream/corrections.md`）。
   之後重新開了三個 PR：#592（F-09）、#593（IDN 連字號）、#594（卡號長度），
   說明和檢查結果在 `docs/upstream/prepared/`；請讀一下三份說明，
   被問到「你們對上游貢獻了什麼」時答得出來。維護者如果回覆，需要人來回應。

## 3. 上台前（12/8 報告）

教授改成 12/8 直接報告成果。分工照提案的角色，依投影片標題：

| 報告人 | 投影片 |
|---|---|
| 沈昱成 | 開場三張（標題、Covering a branch…、Target）、LLM track、Example、A second, independent review…、What we learned、Project management…、Future work |
| 謝宜宸 | Two tracks, measured against the same 119 surviving mutants、Baseline、Mutation score 72% → 90%…、Demo（播放投影片裡的錄影，約 53 秒，有中文字幕） |
| 曾彥熹 | Test strategy: risk decides…、Specification track…、The LLM kills more mutants…、Filters are not enough…、21 findings…、F-09 |

1. 每張投影片的備忘稿有中文講稿；宜宸和彥熹各自的講稿和可能被問的問題另外整理在各自的
   session 資料夾，組長會收齊。
2. Demo 是 Demo 那張投影片裡的影片（`demo/demo.mp4`，12/5 實際執行的錄影，約 53 秒，有中文字幕），
   點一下就播放。上台前在投影用的電腦上試播一次；影片不能播時，用 `demo/sample_output.txt`
   或在終端機執行 `python demo/demo.py`。
3. 講到 AI 的使用方式和兩次審查時請照實講：審查是 AI 做的，組員在最後一週指揮 AI session
   做自己那部分的檢查，沒有任何決定是人親手確認過的。
4. 要重建報告和簡報（需要 Windows 和 Edge）：
   `python -m pipeline.evaluate && python -m pipeline.llm_stats --run opus-5-5`
   `python report/figures.py && python report/build_report.py`

## 怎麼記錄

親手檢查過的項目，請自己開一個分支和一個 pull request，新增 `docs/signoff.md`，寫下你檢查了
哪幾項、結果如何，並在 PR 描述寫 `Part of #19`。請不要請別人或 AI 代為簽核：
提交紀錄上的名字應該就是實際檢查的人。
