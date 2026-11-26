# RegexScope 🧪

> 零依賴 · 離線優先 · 確定性的正規表達式解析、解釋與 ReDoS 安全稽核工具箱
>
> [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md)

🎉 **RegexScope** 是以純 Python 標準庫打造的正規表達式工具箱。它不依賴任何第三方套件，也不呼叫 `re._parser` 這類私有 API——而是透過**自研的遞迴下降剖析器**，將正規表達式拆解成帶有位置資訊的抽象語法樹（AST），並在此之上提供自然語言解釋、ReDoS（正規表達式拒絕服務）風險稽核、跨引擎相容性檢查、宣告式批次測試與 SARIF 報告。所有計算皆在本機完成，不連網、不執行使用者輸入，適合嵌入 CI 作為安全關卡。

## 🎉 介紹

正規表達式是程式碼中最難讀懂、也最容易埋下效能陷阱的一段文字。一個看似無害的 `(a+)+$`，就足以讓執行緒在特製輸入下陷入指數級回溯。商業掃描器往往需要連網、授權，並上傳你的規則——而 RegexScope 反其道而行：

- **完全離線**：所有分析皆在本機進行，規則不外流。
- **零依賴**：只需 Python 3.8+，無須 pip 安裝任何執行期套件。
- **可解釋**：將正規表達式逐段翻譯成白話，支援中英雙語，有助於團隊審查與教學。
- **可量測**：為每條風險規則給出嚴重層級、位置區間與修復建議，並輸出結構化報告。

它既是命令列工具，也是可 `import` 的 Python 函式庫，適合程式碼審查、依賴稽核、教學與 CI 整合等情境。

## ✨ 特性

- 🧩 **自研 AST 剖析器**：支援字面字元、字元類別、預定義簡寫、跳脫、群組（擷取／命名／前後向斷言／原子群組）、量詞（貪婪／惰性）、反向參照與分支選擇，每個節點都附帶精確的文字區間。
- 🗣️ **自然語言解釋**：簡體中文與 English 雙版本，逐層展開正規表達式語意，母語級措辭，絕非機器翻譯。
- 🛡️ **ReDoS 靜態稽核**：`RS1001`–`RS1004` 規則可辨識巢狀量詞、重疊分支、相鄰重疊量詞等災難性回溯模式；純靜態分析，不執行惡意輸入。
- 🌐 **相容性檢查**：`RS2001`–`RS2005` 標記變長後行斷言、原子群組、命名群組語法差異、possessive 量詞等跨引擎陷阱（Python / JavaScript / PCRE）。
- 📊 **多格式報告**：純文字、JSON、Markdown 與 SARIF 2.1.0，可直接對接 GitHub Code Scanning。
- 🧪 **宣告式批次測試**：用 JSON/JSONL 描述「模式 → 輸入 → 預期」，一鍵驗證行為並回傳結構化結果。
- 🚦 **CI 關卡**：`check` 子命令依嚴重層級閾值決定結束碼，輕鬆接入流水線。
- 🔒 **零依賴、離線、確定性**：相同的輸入永遠得到相同的輸出。

## 🚀 快速開始

無須安裝依賴，複製即可執行：

```bash
git clone https://github.com/gitstq/RegexScope.git
cd RegexScope
python3 -m regexscope --help
```

解釋一條正規表達式：

```bash
python3 -m regexscope explain '(?P<year>\d{4})-\d{2}'
```

稽核一條正規表達式的安全性：

```bash
python3 -m regexscope audit '(a+)+$'
```

也可以當作函式庫使用：

```python
from regexscope import parse, to_dict, explain, audit

tree = parse(r"(a+)+$")               # 剖析為 AST
print(to_dict(tree)["type"])          # Concat
print(explain(r"\d+", lang="zh"))     # 自然語言解釋
report = audit(r"(a+)+$")             # 安全稽核
print(report.severity, report.score)  # critical 40
```

安裝為命令列工具（選用）：

```bash
pip install .
regexscope --version
```

## 📖 使用指南

### CLI 子命令

| 命令 | 作用 | 範例 |
| --- | --- | --- |
| `parse` | 輸出 AST，`-f json\|text` | `regexscope parse 'a{2,4}' -f text` |
| `explain` | 自然語言解釋，`-l zh\|en` | `regexscope explain '^\d+$' -l en` |
| `audit` | 安全與相容性稽核，`-f text\|json\|markdown\|sarif` | `regexscope audit '(a\|aa)+' -f sarif` |
| `check` | CI 關卡，`--fail-on` 設閾值 | `regexscope check '\d+' '(a+)+' --fail-on high` |
| `test` | 執行測試案例檔，`-f text\|json` | `regexscope test examples/testcases.json` |

### 稽核規則一覽

| 規則 | 類別 | 嚴重層級 | 說明 |
| --- | --- | --- | --- |
| `RS1001` | ReDoS | 🔴 critical | 巢狀量詞，典型指數級回溯 |
| `RS1002` | ReDoS | 🟠 high | 無界量詞巢狀 |
| `RS1003` | ReDoS | 🟠 high | 量詞群組內存在重疊分支 |
| `RS1004` | ReDoS | 🟡 medium | 相鄰重疊量詞 |
| `RS2001` | 相容性 | 🟠 high | 變長後行斷言 |
| `RS2002` | 可攜性 | 🟢 low | 原子群組依賴版本 |
| `RS2003` | 可攜性 | ℹ️ info | Python 專有命名群組語法 |
| `RS2004` | 可攜性 | ℹ️ info | 惰性萬用字元可比對空字串 |
| `RS2005` | 相容性 | 🟢 low | Python `re` 不支援 possessive 量詞 |

### CI 整合

```yaml
- name: Audit regex patterns
  run: python -m regexscope check '\d{2,4}' '(a+)+$' --fail-on high
```

發現 `high` 以上的風險時，命令會回傳非零結束碼，讓流水線失敗。若要上傳 SARIF 至 GitHub Code Scanning：

```bash
python -m regexscope audit '(a+)+$' -f sarif > results.sarif
```

### 測試案例格式

`examples/testcases.json` 展示完整寫法：

```json
[
  {"pattern": "\\d+", "input": "order-12345", "expect": "match"},
  {"pattern": "^[A-Za-z0-9_]{3,16}$", "input": "ab", "expect": "no-match"},
  {"pattern": "(?P<year>\\d{4})", "input": "2026", "expect": "group", "value": "2026", "group": 1}
]
```

`expect` 支援 `match`、`no-match` 與 `group` 三種。

## 💡 設計迭代

- **v1.0.0 — 從零打造**：最初考慮直接封裝 `re._parser`，但它是 CPython 私有模組，在 3.11 之後結構異動、3.13 起被移除，無法保證跨版本確定性。於是改為自研遞迴下降剖析器：雖然多寫了幾百行程式碼，卻換來完全可控的 AST、精確的位置資訊與真正的零依賴。
- **稽核理念的取捨**：ReDoS 是不可判定問題的近似。我們選擇「保守回報可疑點」而非「證明必然有漏洞」——這更符合 lint 工具的定位：寧可多提醒一次，也不漏掉一條可能拖垮服務的正規表達式。稽核全程只做靜態分析，絕不拿使用者的輸入去實際觸發回溯。
- **報告格式的演進**：從最初只有純文字，逐步加入 JSON（便於程式消費）、Markdown（便於 PR 評論）與 SARIF（便於 CI 關卡）。所有格式共享同一個 `AuditReport` 資料結構，渲染層彼此獨立。
- **相容性維度的補充**：在實測中發現，同一條正規表達式在 Python 與 JavaScript 下行為不同是高頻痛點，因此補上 `RS2001`–`RS2005`，讓工具不只顧及安全，更服務於「可攜性」。

## 📦 打包部署

專案提供一鍵指令稿 `build.sh`，串起語法檢查、單元測試、CLI 冒煙測試、建置與總和檢查碼產生：

```bash
./build.sh                  # 執行檢查；若未安裝 build 工具則略過打包
./build.sh --install-build  # 自動安裝 build 並產出 dist/ 工件
```

或使用 Make：

```bash
make test     # 單元測試
make lint     # 語法編譯檢查
make build    # 產生 sdist + wheel 到 dist/
```

建置產物包含原始碼套件（`.tar.gz`）與通用 wheel（`.whl`，`py3-none-any`），並在 `dist/SHA256SUMS.txt` 附上 SHA-256 總和檢查碼。由於是純 Python 實作，wheel 天生跨平台，可在 Windows / macOS / Linux 上直接安裝：

```bash
pip install regexscope-1.0.0-py3-none-any.whl
```

執行期無須任何第三方依賴；`python -m regexscope` 與 `regexscope` 指令等價。

## 🤝 貢獻

歡迎貢獻！請先閱讀 [CONTRIBUTING.md](CONTRIBUTING.md)。提交遵循 Angular 規範（`feat` / `fix` / `docs` / `refactor` / `test` / `chore` 等）。開發流程：

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
make test
```

請確保新增行為附上單元測試，並同步更新三語文件。發現安全問題請透過 Issue 提交最小可重現的正規表達式，切勿包含真實憑證或隱私資料。

## 📄 授權

本專案採用 [MIT License](LICENSE) 開源。你可自由使用、複製、修改、合併、發布、散發、再授權及／或出售本軟體，只需保留版權宣告與授權宣告。軟體以「現狀」提供，不作任何明示或暗示的擔保。
