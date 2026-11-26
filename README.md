# RegexScope 🧪

> 零依赖 · 离线优先 · 确定性的正则表达式解析、解释与 ReDoS 安全审计工具箱
>
> [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md)

🎉 **RegexScope** 是一个用纯 Python 标准库打造的正则工具箱。它不依赖任何第三方包，也不调用 `re._parser` 这类私有 API——而是用**自研的递归下降解析器**把正则表达式拆解成带位置信息的抽象语法树（AST），再在此之上提供自然语言解释、ReDoS（正则表达式拒绝服务）风险审计、跨引擎兼容性检查、声明式批量测试和 SARIF 报告。全部计算在本地完成，不联网、不执行用户输入，适合嵌入 CI 作为安全门禁。

## 🎉 介绍

正则表达式是代码里最难读懂、也最容易埋下性能陷阱的一段文本。一个看似无害的 `(a+)+$`，就足以让线程在特制输入上陷入指数级回溯。商业扫描器往往要联网、要授权、要上传你的规则——而 RegexScope 反其道而行：

- **完全离线**：所有分析在本地进行，规则不出本机。
- **零依赖**：仅需 Python 3.8+，无需 pip 安装任何运行时包。
- **可解释**：把正则逐段翻译成人话，中英双语，帮助团队评审与教学。
- **可度量**：为每条风险规则给出严重级别、位置区间和修复建议，并输出结构化报告。

它既是命令行工具，也是可 `import` 的 Python 库，适合代码评审、依赖审计、教学和 CI 集成等场景。

## ✨ 特性

- 🧩 **自研 AST 解析器**：支持字面量、字符类、预定义简写、转义、分组（捕获/命名/前后向断言/原子组）、量词（贪婪/懒惰）、反向引用与分支选择，每个节点携带精确的文本区间。
- 🗣️ **自然语言解释**：简体中文与 English 双版本，逐层展开正则语义，母语级措辞，非机器翻译。
- 🛡️ **ReDoS 静态审计**：`RS1001`–`RS1004` 规则识别嵌套量词、重叠分支、相邻重叠量词等灾难性回溯模式；纯静态分析，不执行恶意输入。
- 🌐 **兼容性检查**：`RS2001`–`RS2005` 标记变长后行断言、原子组、命名组语法差异、possessive 量词等跨引擎陷阱（Python / JavaScript / PCRE）。
- 📊 **多格式报告**：文本、JSON、Markdown 与 SARIF 2.1.0，可直接对接 GitHub Code Scanning。
- 🧪 **声明式批量测试**：用 JSON/JSONL 描述「模式 → 输入 → 期望」，一键验证行为，返回结构化结果。
- 🚦 **CI 门禁**：`check` 子命令按严重级别阈值决定退出码，轻松接入流水线。
- 🔒 **零依赖、离线、确定性**：同样的输入永远得到同样的输出。

## 🚀 快速开始

无需安装依赖，克隆即可运行：

```bash
git clone https://github.com/gitstq/RegexScope.git
cd RegexScope
python3 -m regexscope --help
```

解释一条正则：

```bash
python3 -m regexscope explain '(?P<year>\d{4})-\d{2}'
```

审计一条正则的安全性：

```bash
python3 -m regexscope audit '(a+)+$'
```

也可以作为库使用：

```python
from regexscope import parse, to_dict, explain, audit

tree = parse(r"(a+)+$")            # 解析为 AST
print(to_dict(tree)["type"])       # Concat
print(explain(r"\d+", lang="zh"))  # 自然语言解释
report = audit(r"(a+)+$")          # 安全审计
print(report.severity, report.score)  # critical 40
```

安装为命令行工具（可选）：

```bash
pip install .
regexscope --version
```

## 📖 使用指南

### CLI 子命令

| 命令 | 作用 | 示例 |
| --- | --- | --- |
| `parse` | 输出 AST，`-f json\|text` | `regexscope parse 'a{2,4}' -f text` |
| `explain` | 自然语言解释，`-l zh\|en` | `regexscope explain '^\d+$' -l en` |
| `audit` | 安全与兼容性审计，`-f text\|json\|markdown\|sarif` | `regexscope audit '(a\|aa)+' -f sarif` |
| `check` | CI 门禁，`--fail-on` 设阈值 | `regexscope check '\d+' '(a+)+' --fail-on high` |
| `test` | 运行测试用例文件，`-f text\|json` | `regexscope test examples/testcases.json` |

### 审计规则一览

| 规则 | 类别 | 严重级别 | 说明 |
| --- | --- | --- | --- |
| `RS1001` | ReDoS | 🔴 critical | 嵌套量词，典型指数级回溯 |
| `RS1002` | ReDoS | 🟠 high | 无界量词嵌套 |
| `RS1003` | ReDoS | 🟠 high | 量词组内存在重叠分支 |
| `RS1004` | ReDoS | 🟡 medium | 相邻重叠量词 |
| `RS2001` | 兼容性 | 🟠 high | 变长后行断言 |
| `RS2002` | 可移植性 | 🟢 low | 原子组依赖版本 |
| `RS2003` | 可移植性 | ℹ️ info | Python 专有命名组语法 |
| `RS2004` | 可移植性 | ℹ️ info | 懒惰通配符可匹配空串 |
| `RS2005` | 兼容性 | 🟢 low | Python `re` 不支持 possessive 量词 |

### CI 集成

```yaml
- name: Audit regex patterns
  run: python -m regexscope check '\d{2,4}' '(a+)+$' --fail-on high
```

发现 `high` 及以上风险时命令返回非零退出码，从而让流水线失败。若要上传 SARIF 到 GitHub Code Scanning：

```bash
python -m regexscope audit '(a+)+$' -f sarif > results.sarif
```

### 测试用例格式

`examples/testcases.json` 展示了完整写法：

```json
[
  {"pattern": "\\d+", "input": "order-12345", "expect": "match"},
  {"pattern": "^[A-Za-z0-9_]{3,16}$", "input": "ab", "expect": "no-match"},
  {"pattern": "(?P<year>\\d{4})", "input": "2026", "expect": "group", "value": "2026", "group": 1}
]
```

`expect` 支持 `match`、`no-match` 与 `group` 三种。

## 💡 设计迭代

- **v1.0.0 — 从零构建**：最初考虑直接封装 `re._parser`，但它是 CPython 私有模块，在 3.11 之后结构变化、3.13 起被移除，无法保证跨版本确定性。于是改为自研递归下降解析器：虽然多写了几百行代码，却换来了完全可控的 AST、精确的位置信息和真正的零依赖。
- **审计理念的取舍**：ReDoS 是 undecidable 问题的近似。我们选择「保守报告可疑点」而非「证明必然有漏洞」——这更符合 lint 工具的定位：宁可多提醒一次，也不漏掉一条可能拖垮服务的正则。审计全程只做静态分析，绝不拿用户的输入去实际触发回溯。
- **报告格式的演进**：从最初只有纯文本，逐步加入 JSON（便于程序消费）、Markdown（便于 PR 评论）和 SARIF（便于 CI 门禁）。所有格式共享同一个 `AuditReport` 数据结构，渲染层彼此独立。
- **兼容性维度的补充**：在实测中发现，同一条正则在 Python 与 JavaScript 下行为不同是高频痛点，因此补上了 `RS2001`–`RS2005`，让工具不止于安全，更服务于「可移植」。

## 📦 打包部署

项目提供一键脚本 `build.sh`，串起语法检查、单测、CLI 冒烟测试、构建与校验和生成：

```bash
./build.sh                # 运行检查；若未安装 build 工具则跳过打包
./build.sh --install-build  # 自动安装 build 并产出 dist/ 工件
```

或使用 Make：

```bash
make test     # 单元测试
make lint     # 语法编译检查
make build    # 生成 sdist + wheel 到 dist/
```

构建产物包含源码包（`.tar.gz`）与通用 wheel（`.whl`，`py3-none-any`），并在 `dist/SHA256SUMS.txt` 中附带 SHA-256 校验和。由于是纯 Python 实现，wheel 天然跨平台，可在 Windows / macOS / Linux 上直接安装：

```bash
pip install regexscope-1.0.0-py3-none-any.whl
```

运行时无需任何第三方依赖；`python -m regexscope` 与 `regexscope` 命令等价。

## 🤝 贡献

欢迎贡献！请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。提交遵循 Angular 规范（`feat` / `fix` / `docs` / `refactor` / `test` / `chore` 等）。开发流程：

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
make test
```

请确保新增行为附带单元测试，并同步更新三语文档。发现安全问题请通过 Issue 提交最小可复现正则，切勿包含真实凭据或隐私数据。

## 📄 协议

本项目采用 [MIT License](LICENSE) 开源。你可以自由使用、复制、修改、合并、发布、分发、再许可和/或出售本软件，只需保留版权声明与许可声明。软件按「原样」提供，不作任何明示或暗示的担保。
