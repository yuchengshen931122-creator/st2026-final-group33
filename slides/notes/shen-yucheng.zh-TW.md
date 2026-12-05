# 昱成的簡報段落：講稿與問答

12/8 上台用。由主 session 的 AI 助理依投影片備忘稿起草（2026-12-04）；請昱成自己唸一遍、
改成自己的說法。數字都取自 repo（`results/summary.json`、`results/report_numbers.json`）。
投影片以標題標示。

## 順序與交接

| # | 投影片 | 講者 |
|---|---|---|
| 1 | Mutation-Guided LLM Test Generation for the validators Python Library | 昱成 |
| 2 | Covering a branch is not the same as checking its result | 昱成 |
| 3 | Target: python-validators/validators | 昱成 |
| 4 | Two tracks, measured against the same 119 surviving mutants | 宜宸 |
| 5 | Baseline: 119 of 423 mutants in the six modules survive the upstream tests | 宜宸 |
| 6 | Test strategy: risk decides where the tests go | 彥熹 |
| 7 | Specification track: tests designed from the docstrings and the RFCs | 彥熹 |
| 8 | LLM track: one prompt per surviving mutant, four filters, review | 昱成 |
| 9 | Example: a surviving mutant and the test the model wrote for it | 昱成 |
| 10 | Mutation score 72% → 90%, and 96% without equivalent mutants | 宜宸 |
| 11 | The LLM kills more mutants; the specification finds the defects | 彥熹 |
| 12 | Filters are not enough: review rejected 17 of 70 tests… | 彥熹 |
| 13 | A second, independent review changed 20 of 188 recorded decisions | 昱成 |
| 14 | 21 findings, all from the specification track; 8 were already known upstream | 彥熹 |
| 15 | F-09: private=False lets every IPv6 address through | 彥熹 |
| 16 | Demo: one mutant through the pipeline, then one finding | 宜宸 |
| 17 | What we learned | 昱成 |
| 18 | Project management, upstream, and use of AI | 昱成 |
| 19 | Future work | 昱成 |

三人的講稿合計：昱成約 9 分鐘、宜宸約 5 分 15 秒、彥熹約 8 分鐘，共約 22 分鐘。若時間限制較短，
最容易縮的是第 2、9、18 張（各可縮到 30 秒）。

---

## 1. 標題

> 大家好，我們是第 33 組，我是組長沈昱成，組員是謝宜宸和曾彥熹。我們的題目是：用 mutation
> testing 引導大型語言模型，替開源函式庫 validators 補測試，並且跟課堂教的規格導向測試設計放在
> 一起比較，看兩種方法各自找到什麼。

## 2. Covering a branch is not the same as checking its result

> 先看一個我們在目標函式庫量到的真實數字。hostname 這個模組，上游測試的分支覆蓋率是 100%，
> 但 mutmut 產生的 52 個 mutant 有 14 個存活，mutation score 只有 73%。
>
> （指右邊）這是其中一個存活的 mutant：把 rfc_1034 的預設值從 False 改成 True。上游的 1,574 個
> 測試全部照樣通過，表示沒有任何測試在檢查這個預設值。這就是 lab 學到的：執行到程式碼，
> 不代表檢查了結果。我們想知道：LLM 能不能補上這些缺口，以及這樣夠不夠。

## 3. Target: python-validators/validators

> 目標專案是 validators，一個 MIT 授權的 Python 函式庫，判斷字串是不是合法的 email、URL、
> 網域、IP、卡號等等。選它有三個原因：每個函式都是「字串進、合法或不合法出」，很適合做等價
> 分割和邊界值；正確答案寫在 RFC 和 ISO 標準裡，有獨立的 oracle；而且它的 CI 沒有量覆蓋率，
> 也沒有量 mutation score。
>
> （指右表）提案的三個目標：G1 達成；G3 是今天的主體；G2 要求至少一個 PR 被合併，目前還沒有，
> 後面會照實說明。接下來請宜宸說明我們怎麼量。

## 8. LLM track: one prompt per surviving mutant, four filters, review

> 第二條路線是 LLM。每個存活的 mutant 給模型一份提示：模組原始碼、mutant 的 diff、現有的測試，
> 要求它寫一個「在原始程式通過、在 mutant 上失敗」的測試；它也可以回答 EQUIVALENT 或
> NO_SPEC_TEST。模型是 Claude Opus 5.5。
>
> （指右圖）119 個提示，75 個回答是測試、39 個說是等價。四道過濾器依序檢查：格式正確、在原始
> 程式通過、跑十次都穩定、真的殺掉 mutant。沒通過的送回去修一次，救回 4 個，共 70 個。再對照
> 規格審查兩輪，最後接受 53 個。

## 9. Example: a surviving mutant and the test the model wrote for it

> 舉剛剛那個 rfc_1034 預設值的 mutant。上面是 mutmut 的修改，下面是模型寫的測試，一字未改：
> 預設情況下，結尾有點的主機名稱要被拒絕。它在原始程式通過、在 mutant 上失敗，所以 mutant 被殺掉。
>
> 重點是：從 RFC 出發的人不會想到要寫「rfc_1034 的預設值是關閉的」這種測試，但 mutant 的 diff
> 直接告訴模型這裡沒人檢查。接下來請宜宸說明整體分數。

## 13. A second, independent review changed 20 of 188 recorded decisions

> 這一頁是對我們自己的檢查。第一輪審查是由建 pipeline 的同一個 AI 助理做的，等於作者審自己。
> 所以我們另外開了兩個全新的 AI agent，只給 repo、不給理由，要它們從標準原文和自己跑的指令
> 重新判斷每一項，再跟紀錄比對。
>
> 188 項裡 165 項一致，20 項不同意，3 項不確定。量測本身完全站得住：kill matrix 逐位元組重現。
> 站不住的是判斷：有 4 個被接受的 LLM 測試，其實是在斷言函式庫現在的行為，而不是標準；有 4 個
> 被我們歸為「規格外」的 mutant，其實能用合乎標準的輸入殺掉；21 個 finding 裡有 8 個上游早就
> 知道。這些都已經修正。要強調：第二次審查也是語言模型做的，是第二意見，不是人工簽核。
> 接下來請彥熹講 findings。

## 17. What we learned

> 總結四點。第一，覆蓋率、mutation score、規格測試回答三個不同的問題：程式有沒有被執行、結果
> 有沒有被檢查、程式做的事對不對。hostname 說明前兩者的差距，card 說明後兩者的差距。
>
> 第二，兩條路線互補，而且有順序：先做規格測試找缺陷，再用 mutant 引導的生成補規格沒寫到的地方。
>
> 第三，LLM 需要一個懂規格、而且不是作者本人的審查者：17 個測試、10 個等價判斷過不了審查，
> 獨立的第二次審查又改了 20 個決定。
>
> 第四，在原始程式上失敗不等於測試寫錯：被過濾器丟掉的那一個測試，其實指到一個真的缺陷。

## 18. Project management, upstream, and use of AI

> 專案管理：所有東西都在一個 GitHub repo，計畫開成 issue 和里程碑，每項工作用分支和 pull request
> 合併，CI 跑 lint、上游測試、我們的測試和覆蓋率，main 上還會重跑 mutation 檢查。我們三個人共用
> 一台電腦和我的 GitHub 帳號，所以 commit 紀錄看不出分工，分工寫在報告 6.2 節。
>
> 上游：最早開的三組 issue 和 PR 事後發現都跟上游已有的重複，兩個還有瑕疵，我們自己關掉並留言
> 說明，這是做得最差的部分，教訓是回報之前先搜尋。之後照正確做法重開了三個 PR，#592 到 #594，
> 都還在等維護者。
>
> AI 的使用：LLM 路線本身是實驗對象；Claude Code 協助寫 pipeline、規格測試初稿、報告和簡報，
> 也做了第一輪審查；第二輪由獨立的 AI agent 進行；最後一週，宜宸和彥熹各自指揮 AI session 完成
> 自己那部分的檢查。沒有任何審查決定是人親手確認過的。

## 19. Future work

> 最後是未來展望。上游：先把三個 PR 走完審查；之後把上游還不知道的七個缺陷，一次一個回報，
> 每個附修正和測試。方法：LLM 路線這次只有一個模型跑一次，下一步用 API 跑多次、多個模型，量出
> 變異和成本；把規格直接放進提示，看能不能減少違反標準的測試；在原始程式上失敗的測試交給人
> 當作缺陷候選；等價 mutant 的差異比對變成 pipeline 的固定步驟。最後，請組員親手抽查一部分 AI
> 的審查決定，量 AI 和人的判斷有多一致。謝謝大家。

---

## 昱成那段最可能被問的問題

**Q1. 為什麼選 mutmut 和 Claude？**
提案就寫了 mutmut 2.5.1；mutmut 3 在 Windows 上不能跑。模型用 Claude Opus 5.5，因為沒有 API key，
提示是由 Claude Code 的 sub-agent 批次回答，報告 5.2 節列為效度威脅。

**Q2. LLM 寫的測試你們有改嗎？**
沒有。被接受的 53 個測試，函式本體和模型寫的一字不差；不對的就退回並寫理由（`llm/REVIEW.md`）。

**Q3. 第二次審查也是 AI，怎麼算獨立？**
它們沒有拿到先前的對話和理由，只拿到 repo，被要求從標準原文和自己跑的指令重新判斷，再跟紀錄
比對。它和第一輪是同一家族的模型，可能有共同的盲點，報告有寫；它是第二意見，不是人工簽核。

**Q4. G2 沒達成，Impact 怎麼算？**
照實說：上游最後一次合併是 10/22，三個 PR 都還在等維護者核准 CI。社群貢獻者審過 #592 和 #594，
都同意；#592 建議的測試我們已補進 PR，兩則審查也都回覆了。三個分支在 Python 3.11 到 3.14 上都通過上游完整測試。

**Q5. 你們三個人怎麼分工？**
提案的角色照舊：昱成協調和 LLM pipeline、宜宸量測和 CI、彥熹測試策略和上游。實作集中在
11/21 到 11/24，由昱成主導並大量使用 AI；最後一週宜宸和彥熹各自指揮 AI session 完成自己那部分的
檢查；上台各講自己負責的部分。共用一台電腦和一個帳號，所以以報告 6.2 節為準。
