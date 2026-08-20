<p align="center">
  <img src="https://img.shields.io/badge/license-Apache%202.0-blue.svg" alt="License">
  <img src="https://img.shields.io/badge/python-3.9%2B-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/skills-817-orange.svg" alt="Skills">
  <img src="https://img.shields.io/badge/status-MVP-brightgreen.svg" alt="Status">
</p>

<h1 align="center">🛡️ AI 安全运营助手（Security Copilot）</h1>

<p align="center">
  一个接入 <b>817 个开源安全技能</b>的 AI 助手，让安全团队用自然语言完成<br>
  <b>「告警研判 → 技能推荐 → 排查步骤 → MITRE/NIST 映射报告」</b>全流程
</p>

---

## 它能做什么

安全分析师把一条告警 / 日志片段 / 现象描述粘贴进去，这个助手会：

| # | 能力 | 说明 |
|---|------|------|
| 1 | **技能检索与推荐** | 从 817 个安全技能中秒级匹配 Top 5，并解释"为什么推荐"（命中哪些关键词） |
| 2 | **告警研判** | 生成一步步可执行的排查计划（每步含工具名 + 期望输出） |
| 3 | **合规报告生成** | 自动输出含 **MITRE ATT&CK** 与 **NIST CSF** 映射的 Markdown 报告，可直接用于审计 |
| 4 | **攻击性技能拦截 Gate** | 红队 / 渗透 / C2 / 攻击执行类技能（共 136 个）自动拦截，只开放防御侧，合规可控 |

**示例**：输入「LSASS 进程被异常访问，疑似凭据窃取」→

```
推荐技能：detecting-credential-dumping-techniques（threat-detection）
         detecting-t1003-credential-dumping-with-edr（threat-hunting）
         detecting-mimikatz-execution-patterns（threat-hunting）
         detecting-pass-the-hash-attacks（threat-hunting）

排查步骤：1. 确认告警来源与时间线  →  2. 按技能执行取证  →  3. 交叉验证形成结论

报告映射：MITRE ATT&CK T1003 · NIST CSF RS.AN-03
```

---

## 它基于什么做的

本项目是站在巨人肩膀上的产品化封装，核心安全知识来自开源项目：

> **[Anthropic-Cybersecurity-Skills](https://github.com/mukul975/Anthropic-Cybersecurity-Skills)** by [@mukul975](https://github.com/mukul975)
> —— 817 个安全技能、29 个领域、6 大框架映射（MITRE ATT&CK / NIST CSF / D3FEND / ATLAS / AI RMF / F3），Apache 2.0 可商用。

我们做的产品化工作（不重复造轮子）：

| 层 | 本项目做的事 |
|----|-------------|
| 技能层 | 直接复用 817 个 skill（`skills-repo/`，只读），零改造 |
| 检索层 | 基于 `index.json` + frontmatter 的关键词打分检索 + 中文安全术语词典 |
| 安全层 | 授权 Gate：防御/攻击分类，攻击性技能拦截留痕 |
| 编排层 | FastAPI + LLM（DeepSeek / 任意 OpenAI 兼容模型）生成研判与报告 |

> 技能与模型解耦：任何支持 OpenAI 兼容接口的 LLM（DeepSeek / GPT / 开源模型）都可接入。

---

## 快速开始

### 1. 环境要求

- Python 3.9+（已验证 3.9.6）
- Git
- DeepSeek API Key（可选，没有则用 mock 跑通链路）

### 2. 启动

```bash
git clone https://github.com/kiki-lgtm-dot/security-copilot.git
cd security-copilot/backend
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
cp ../.env.example .env          # 填入 DEEPSEEK_API_KEY（可留空用 mock）
./.venv/bin/uvicorn app.main:app --reload --port 8000
```

打开 **http://localhost:8000**，粘贴告警即可体验。

### 3. 运行测试

```bash
cd backend
./.venv/bin/pytest -q            # 16 个 mock 测试，离线可跑
```

### 4. API 示例

```bash
# 健康检查
curl http://localhost:8000/api/v1/health

# 技能检索
curl -X POST http://localhost:8000/api/v1/skills/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"LSASS credential dumping","limit":5}'

# 告警研判
curl -X POST http://localhost:8000/api/v1/triage \
  -H 'Content-Type: application/json' \
  -d '{"alert_text":"检测到 LSASS 进程被异常访问，疑似凭据窃取"}'
```

---

## 架构

```text
用户输入告警
    ↓
技能检索引擎（817 个 skill，关键词打分 + 中文词典）
    ↓
授权 Gate（防御/攻击分类，攻击性技能拦截）
    ↓
加载技能正文（渐进式，不撑爆上下文）
    ↓
LLM 生成排查计划（DeepSeek / OpenAI 兼容，宽容解析 + 有限重试）
    ↓
MITRE ATT&CK / NIST CSF 映射报告（Markdown）
    ↓
任务持久化（结构化文件，进程重启可恢复）
```

```
security-copilot/
├── backend/                # FastAPI 后端
│   ├── app/
│   │   ├── api/            # API 路由
│   │   ├── core/           # 配置、授权 Gate
│   │   ├── schemas/        # Pydantic 校验
│   │   ├── services/       # 检索、研判、LLM、持久化
│   │   │   └── prompts/    # Prompt 模板
│   │   ├── static/         # 验收界面（单 HTML）
│   │   └── main.py
│   └── tests/              # 16 个 mock 测试
├── skills-repo/            # 817 个技能（原仓库快照，只读）
├── docs/                   # 技术文档
└── data/                   # 任务记录（运行时生成）
```

---

## 路线图

| 阶段 | 状态 | 内容 |
|------|------|------|
| P0 告警研判闭环 | ✅ 已完成 | 技能检索 + 研判 + 报告 + 授权拦截 |
| P1 增强 | 🚧 规划中 | 语义向量检索、多轮对话、SSE 流式、PDF 导出、取证工作流 |
| P2 增长 | 📋 规划中 | 技能库管理后台、企业自有 playbook 导入 |
| P3 扩展 | 📋 规划中 | 反欺诈(F3)/AI 安全专项技能包 |

---

## 合规与免责声明

- **防御侧优先**：本项目默认只开放防御侧技能；攻击性技能（红队/渗透/C2）被授权 Gate 拦截。
- **授权使用**：本项目及所依赖的技能库仅用于**合法的、被授权的安全测试与防御**。请遵守当地法律与所在组织的授权范围。
- **AI 输出需人工复核**：LLM 生成内容可能存在不准确，关键结论务必由专业安全人员复核后再行动。
- 上游技能库的授权条款见 [`skills-repo/SECURITY.md`](skills-repo/SECURITY.md)。

---

## 致谢

- 安全技能库：[Anthropic-Cybersecurity-Skills](https://github.com/mukul975/Anthropic-Cybersecurity-Skills) by [@mukul975](https://github.com/mukul975)（Apache 2.0）
- 技能标准：[agentskills.io](https://agentskills.io)
- 框架参考：MITRE ATT&CK / NIST CSF / D3FEND / ATLAS / AI RMF / F3

## 许可证

本项目采用 [Apache License 2.0](LICENSE)，与上游技能库保持一致。
