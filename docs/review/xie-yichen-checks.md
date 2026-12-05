# 組員複核指南第 1 節（宜宸的部分）：執行結果

2026-12-04，宜宸要求後由 Claude Opus 5.5 在昱成電腦上的分支 session 執行。
**這是 AI 執行的結果，不是宜宸親手檢查的紀錄**（理由見最後一節）。

所有指令都在獨立的新 clone 執行，沒有動到 OneDrive 的工作副本：
- clone：`C:/g33work/yichen/repo`，main 在 `c8629d1`
- 子模組：`22786cc`
- Python 3.13.9

## 0. 準備

`python -m pytest tests`：852 passed、72 xfailed，與指南寫的相同。

## 1.1 交叉驗證：`python -m pipeline.crosscheck`

| 模組 | mutmut run | 我們的執行器 | 逐一比對 | 判定不同 | 對不上 |
|---|---|---|---|---|---|
| email | killed 31 / survived 16 | 31 / 16 | 47 | 0 | 0 |
| hostname | 38 / 14 | 38 / 14 | 52 | 0 | 0 |
| ip_address | 35 / 6 | 35 / 6 | 41 | 0 | 0 |

- 三個模組都是 `identical: True`，140 個 mutant 逐一一致。
- 重新產生的 `results/crosscheck.json` 和 repo 裡紀錄的檔案逐位元組相同。

## 1.2 殺傷矩陣：`python -m pipeline.killmatrix`

- 結果 `75/119 survivors killed`，與指南相同。
- 重新產生的 `results/killmatrix.json` 和紀錄的檔案逐位元組相同（SHA-256 開頭 `69377fa8e7f7`）。

## 1.3 抽查存活的 mutant（12 個，四個類別都有）

做法分兩步：

1. 先讀 `results/mutation/baseline/<模組>.json` 的 diff 和原始碼前後文，自己判斷理由是否成立。
2. 再用 `python -m pipeline.probe` 輸入刻意挑的值，比較原始程式和 mutant 的結果。

| Mutant | 紀錄的分類 | 判斷 | 依據 |
|---|---|---|---|
| email:61.1 | equivalent | 成立 | 第 58 行已確定只有一個 `@`，`rsplit("@", 1)` 和 `rsplit("@", 2)` 結果相同；4 個輸入都 SAME |
| url:86.1 | equivalent | 成立 | `_validate_auth_segment` 只收到 `urlsplit` 切出的 netloc 中 `@` 之前的部分，不可能含 `/`、`?`、`#`、`@`，整個 `all(...)` 永遠為 True；4 個輸入都 SAME |
| url:120.1 | equivalent | 成立 | 第 102 行已排除兩個以上的 `@`，這行只在剛好一個 `@` 時執行；3 個輸入都 SAME |
| url:142.0 | equivalent | 成立 | 前一行 `optional_segments = True`，`True & x` 等於 `x`；4 個輸入都 SAME |
| hostname:44.1 | equivalent | 成立 | 外層條件是 `value.count(":") == 1`；4 個輸入都 SAME |
| domain:101.2 | equivalent | 成立 | 任何 n ≥ 1，`rsplit(".", n)[-1]` 都是最後一個點之後的字串；4 個輸入都 SAME |
| domain:106.0 | equivalent | 成立 | 加入的 `X` 落在已含 `a-z`（且 IGNORECASE）的字元類別裡；`0-9-X` 的 `-` 是字面字元而非範圍；比對的字串是 IDNA 編碼後的 ASCII；5 個輸入都 SAME |
| domain:116.3 | equivalent | 成立 | 同 domain:101.2；3 個輸入都 SAME |
| ip_address:90.0 | equivalent | 成立 | 錯誤訊息在第 93 行被攔下並轉成 `False`，外部看不到；`ValidationError` 也沒有 `reason`；3 個輸入都 SAME |
| url:109.3 | equivalent on current CPython | 成立 | 3.13.9 的 `urlsplit('http://[::1]]/')` 直接丟出 `ValueError`，這行到不了。我另外用本機的 Python 3.10.0 驗證：同一個輸入會被放行（netloc 為 `[::1]]`），所以「只在新版 CPython 上等價」的說法正確 |
| domain:20.0 | marker-only | 成立 | 只有 `example.xxcomxx` 會 DIFFERENT（原始拒絕、mutant 接受）；`example.com`、`example.COM`、`example.xcomx` 都 SAME。`COM` 仍在 `_tld.txt` 裡 |
| domain:135.0 | outside the specification | 成立 | 合法與否不變，只有 `.reason` 的錯誤文字多了 `XX`；文件沒有規定這段文字 |

## 1.4 第一輪漏掉的例子：`hostname:40.0`

- `hostname('[X::1]:80')`：原始程式拒絕、mutant 接受，DIFFERENT，所以它不是「規格外」。這個 mutant 現在由 `tests/review/` 殺掉。
- 順帶看到 `hostname('[X]:80')` 在原始程式是 `True`，這就是 finding F-07（中括號裡不是 IPv6 也被接受）。

## 上游狀態（昱成要決定的部分）

- 三個 PR 都還開著、可合併，上游還沒有合併任何一個。
- 上游 CI 仍是 `action_required`，等維護者核准。
- 從 11/24 起上游沒有合併任何 PR。
- #591 目前只有我們 11/24 的留言。

| PR | 新動態 |
|---|---|
| #592（F-09） | 11/27 有一則 review，作者 `mjanthony819` 不是維護者（author_association NONE），內容正面，說明了使用了 AI。他建議加一兩列測試，把「文件用與過渡位址段（`2001:db8::/32`、`2002::/16`）在 `private=False` 下視為公開」固定下來，以免和 IPv4 那邊的對稱性日後走樣。不是要求修改 |
| #594（卡號長度） | 11/29 同一人的 review：在本機驗證通過，沒有要求修改；提到 2017 版 ISO 可能意味下限是 10，但認為 8 合理 |
| #593（IDN 連字號） | 沒有回應 |

要不要回應、或替 #592 補那兩列測試，都是用昱成帳號的公開動作，需要昱成決定。

## 這份結果能不能當作宜宸的簽核

不能直接當。指南「怎麼記錄」寫的是：親手檢查過的項目要用**自己的帳號**開 PR 新增
`docs/signoff.md`，並且「請不要請別人或 AI 代為簽核」。

這次的指令、比對和判斷都是 AI 做的，所以如果要寫進 repo，應該寫成：

> 2026-12-04 由 Claude Opus 5.5 應謝宜宸要求重跑第 1 節，結果全部與紀錄一致。

另外兩件事要注意：

- 目前 repo 的 collaborator 只有昱成，宜宸還沒有權限開 PR。
- 宜宸若想真正簽核，可以挑上表任一兩項自己讀 diff、自己跑一次 probe，再用自己的帳號記錄。
  這樣上台被問到時也答得出來。

---

**組長註記（2026-12-04）。** 這份檔案由宜宸指揮的 AI session 寫成，內容未改。組內三人共用
一台電腦和昱成的 GitHub 帳號，所以不另外開帳號或加 collaborator；誰做了什麼記在報告 6.2 節。
上面提到的 #592 補測試已由彥熹那邊的 session 準備好（`docs/upstream/review-replies.md`），
12/4 經昱成同意後已推送到 #592，#592 和 #594 的審查也都回覆了。

