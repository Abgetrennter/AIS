# Design Document

## Overview

AI 内在议会 v0.1 采用轻量 CLI 架构。用户输入一个议题后，系统读取默认智能体配置，按固定顺序执行 2 轮讨论。每个智能体先通过在线 LLM API 生成结构化私有内心草稿 `private_thought` 并保存到该智能体私有记忆，再基于该草稿生成公开发言 `public_speech` 进入公开 transcript。全部角色完成发言后，系统调用一次“见证者”整理过程张力，不输出结论式建议。

设计原则：

- KISS：先实现 CLI、JSON 文件和顺序调用，不引入 Web UI、数据库或多智能体框架。
- YAGNI：只支持 v0.1 明确需要的角色、轮次、持久化和 API 配置。
- DRY：提示词构建、结构化解析、文件读写集中封装，避免各处拼接。
- SOLID：CLI、编排、模型客户端、提示词、存储各自单一职责，通过小接口协作。

## Steering Document Alignment

### Technical Standards (tech.md)

项目当前没有 `.spec-workflow/steering/tech.md`。本设计先采用以下临时技术标准：

- 使用 Python 作为 v0.1 实现语言，优先标准库。
- 在线 API 客户端采用 OpenAI-compatible Chat Completions 形态作为第一版接口，因为它能覆盖 OpenAI 及许多兼容服务。
- API key 只从环境变量读取，不写入仓库。
- 数据文件使用 JSON，便于调试、测试和迁移。

### Project Structure (structure.md)

项目当前没有 `.spec-workflow/steering/structure.md`。v0.1 将使用小型 `src` 布局：

```text
ai议会/
├── src/
│   └── inner_council/
│       ├── __init__.py
│       ├── cli.py
│       ├── config.py
│       ├── models.py
│       ├── agents.py
│       ├── prompts.py
│       ├── llm_client.py
│       ├── parser.py
│       ├── storage.py
│       └── orchestrator.py
├── configs/
│   ├── agents.default.json
│   └── config.example.json
├── data/
│   ├── sessions/
│   └── memory/
├── tests/
└── .env.example
```

`data/` 下的运行数据应加入 `.gitignore`，只保留目录说明文件或示例。

## Code Reuse Analysis

当前仓库没有可复用的应用代码。仅复用已有 spec workflow 文档作为需求来源。

### Existing Components to Leverage

- **requirements.md**：作为 v0.1 功能边界和验收标准来源。
- **Python 标准库**：`argparse`、`dataclasses`、`json`、`pathlib`、`datetime`、`uuid`、`urllib.request`。

### Integration Points

- **Online LLM API**：通过 `LLMClient` 接口接入 OpenAI-compatible Chat Completions。
- **Local File Storage**：通过 `Storage` 封装读写 `data/sessions` 和 `data/memory`。

## Architecture

整体采用单进程、顺序编排架构。

```mermaid
graph TD
    A["CLI 输入议题"] --> B["ConfigLoader"]
    B --> C["AgentLoader"]
    C --> D["CouncilOrchestrator"]
    D --> E["PromptBuilder"]
    E --> F["LLMClient"]
    F --> G["ResponseParser"]
    G --> H["Storage"]
    H --> D
    D --> I["公开 transcript 输出"]
    D --> J["见证者过程整理"]
```

运行流程：

1. CLI 读取 `--topic` 或交互式输入。
2. `ConfigLoader` 读取模型、轮次、超时、重试等配置。
3. `AgentLoader` 读取默认角色配置并验证字段完整性。
4. `CouncilOrchestrator` 创建 session。
5. 每轮按角色顺序先构建私有内心草稿 prompt，调用模型并解析 `private_thought`。
6. `private_thought` 写入对应角色 memory。
7. 基于该角色本轮 `private_thought` 构建公开发言 prompt，调用模型并解析 `public_speech`。
8. `public_speech` 写入 session transcript。
9. 所有轮次结束后调用见证者 prompt 生成 process reflection。
10. CLI 打印公开 transcript 和 process reflection，并提示本地保存路径。

### Modular Design Principles

- **Single File Responsibility**：每个模块只处理一个领域。
- **Component Isolation**：模型客户端不关心角色和存储；存储不关心 API。
- **Service Layer Separation**：编排层负责流程，提示词层负责上下文构造。
- **Utility Modularity**：解析与修复逻辑集中在 `parser.py`。

## Components and Interfaces

### `cli.py`

- **Purpose:** 提供命令行入口。
- **Interfaces:**
  - `main(argv: list[str] | None = None) -> int`
- **Dependencies:** `config.py`、`agents.py`、`storage.py`、`llm_client.py`、`orchestrator.py`
- **Reuses:** Python `argparse`

CLI 参数：

```text
python -m inner_council --topic "我想开始一个副业" --rounds 2
python -m inner_council
```

### `config.py`

- **Purpose:** 读取并验证运行配置。
- **Interfaces:**
  - `load_config(path: Path | None) -> AppConfig`
  - `resolve_api_key(config: AppConfig) -> str`
- **Dependencies:** `models.py`
- **Reuses:** `json`、`os.environ`

配置优先级：

1. CLI 参数。
2. 本地 config 文件。
3. 默认值。
4. API key 从环境变量读取。

### `models.py`

- **Purpose:** 定义核心数据结构。
- **Interfaces:** dataclasses 或 TypedDict。
- **Dependencies:** 无业务依赖。

核心模型见“Data Models”。

### `agents.py`

- **Purpose:** 读取和验证智能体配置。
- **Interfaces:**
  - `load_agents(path: Path | None) -> list[AgentProfile]`
  - `validate_agent(agent: AgentProfile) -> None`
- **Dependencies:** `models.py`

### `prompts.py`

- **Purpose:** 构建智能体 turn prompt、修复 prompt、见证者 prompt。
- **Interfaces:**
  - `load_prompt_set(path: Path | None) -> PromptBook`
  - `PromptRenderer.render(section: PromptSection, values: dict) -> list[Message]`
  - `PromptRenderer.build_private_thought_messages(context: AgentTurnContext) -> list[Message]`
  - `PromptRenderer.build_public_speech_messages(context: AgentTurnContext, private_thought: str) -> list[Message]`
  - `format_context_stream(public_transcript: list[PublicTurn], own_memory: AgentMemory) -> str`
- **Dependencies:** `models.py`

提示词协议详见“Prompt Protocol”。

### `llm_client.py`

- **Purpose:** 隔离在线 API 调用。
- **Interfaces:**
  - `class LLMClient: complete(messages: list[Message]) -> str`
  - `class OpenAICompatibleClient(LLMClient)`
- **Dependencies:** `config.py`、`models.py`
- **Reuses:** `urllib.request`

v0.1 只需要一个最小客户端：

```text
POST {base_url}/chat/completions
Authorization: Bearer {api_key}
Content-Type: application/json
```

### `parser.py`

- **Purpose:** 解析和验证模型结构化输出。
- **Interfaces:**
  - `parse_private_thought(raw_text: str) -> PrivateThoughtResult`
  - `parse_public_speech(raw_text: str) -> PublicSpeechResult`
  - `parse_reflection(raw_text: str) -> ProcessReflection`
- **Dependencies:** `models.py`

解析规则：

- 优先按完整 JSON 对象解析。
- 允许模型输出包裹在 Markdown code fence 中，解析前剥离。
- 必填字段缺失、类型错误或空字符串视为失败。

### `storage.py`

- **Purpose:** 本地持久化。
- **Interfaces:**
  - `create_session(topic: str, agents: list[AgentProfile], rounds: int) -> SessionRecord`
  - `append_public_turn(session_id: str, turn: PublicTurn) -> None`
  - `append_private_thought(agent_id: str, note: PrivateNote) -> None`
  - `save_reflection(session_id: str, reflection: ProcessReflection) -> None`
  - `load_agent_memory(agent_id: str) -> AgentMemory`
- **Dependencies:** `models.py`
- **Reuses:** `pathlib`、`json`

写入策略：

- 每个 turn 后立即保存，降低中断丢失风险。
- JSON 使用 UTF-8 和缩进格式，便于人工检查。

### `orchestrator.py`

- **Purpose:** 执行议会流程。
- **Interfaces:**
  - `run_session(topic: str, config: AppConfig, agents: list[AgentProfile]) -> SessionRecord`
- **Dependencies:** `prompts.py`、`llm_client.py`、`parser.py`、`storage.py`

职责边界：

- 负责轮次和角色顺序。
- 负责 parse 失败后的单次 repair。
- 不直接拼接 prompt，不直接写文件细节。

## Data Models

### `AppConfig`

```text
- provider: str
- model: str
- base_url: str
- api_key_env: str
- timeout_seconds: int
- retry_count: int
- default_rounds: int
- agents_path: Path | None
- data_dir: Path
```

### `AgentProfile`

```text
- id: str
- name: str
- core_drive: str
- protected_need: str
- fear: str
- speaking_style: str
- responsibility: str
- boundaries: list[str]
```

默认角色：

```text
期待者：愿景、兴奋、可能性、想象中的新身份。
享乐者：自由、轻松、放松、好玩、即时满足。
未来者：长期意义、成长、复利、责任。
现实者：时间、精力、成本、环境、执行条件。
焦虑者：风险、失控、失败预演、预案。
照顾者：边界、疲惫、身体感受、恢复需求。
```

### `Message`

```text
- role: "system" | "user" | "assistant"
- content: str
```

### `AgentTurnContext`

```text
- session_id: str
- topic: str
- round_index: int
- total_rounds: int
- agent: AgentProfile
- own_memory: AgentMemory
- public_transcript: list[PublicTurn]
```

### `PrivateThoughtResult`

```text
- private_thought: str
```

### `PublicSpeechResult`

```text
- public_speech: str
```

### `PublicTurn`

```text
- round_index: int
- agent_id: str
- agent_name: str
- public_speech: str
- created_at: str
```

### `PrivateNote`

```text
- session_id: str
- topic: str
- round_index: int
- private_thought: str
- created_at: str
```

### `AgentMemory`

```text
- agent_id: str
- notes: list[PrivateNote]
```

v0.1 直接保留全部 notes。后续如果上下文过长，再加入记忆摘要。

### `SessionRecord`

```text
- id: str
- topic: str
- created_at: str
- rounds: int
- agents: list[{id, name}]
- transcript: list[PublicTurn]
- reflection: ProcessReflection | None
```

### `ProcessReflection`

```text
- tensions: list[str]
- repeated_themes: list[str]
- overlooked_voices: list[str]
- unresolved_questions: list[str]
- closing_observation: str
```

### `PromptMessageTemplate`

```text
- role: "system" | "user" | "assistant"
- content: str
```

### `PromptSection`

```text
- messages: list[PromptMessageTemplate]
```

### `PromptBook`

```text
- private_thought: PromptSection
- public_speech: PromptSection
- reflection: PromptSection
- repair_private_thought: PromptSection
- repair_public_speech: PromptSection
```

## Prompt Protocol

提示词配置使用标准 Chat Completions message list 结构。每个阶段包含一个 `messages` 数组，数组元素只使用 `role` 和 `content`：

```json
{
  "private_thought": {
    "messages": [
      {"role": "system", "content": "...global_rules..."},
      {"role": "system", "content": "...agent_persona..."},
      {"role": "user", "content": "...{context_stream}..."}
    ]
  }
}
```

### 可用模板变量

```text
{topic}
{round_index}
{total_rounds}
{agent_name}
{agent_core_drive}
{agent_protected_need}
{agent_fear}
{agent_speaking_style}
{agent_responsibility}
{agent_boundaries}
{own_memory}
{public_transcript}
{context_stream}
{private_thought}
{raw_text}
```

`context_stream` 按轮次包含公开会议记录和当前角色自己的私有内心草稿，不包含其他角色的私有思考。

### 私有思考阶段

```text
- message list 注入 global rules、agent persona、topic、context_stream、元思考引导、JSON contract。
- 模型可以在内部进行元思考，但只允许输出 `private_thought` JSON。
```

### 公开发言阶段

```text
- message list 注入 global rules、agent persona、topic、context_stream、当前轮 private_thought、公开发言指令、JSON contract。
- 只允许输出 `public_speech` JSON，不保存公开阶段额外思考。
```

### 智能体输出约束

有效输出必须满足：

```json
{
  "private_thought": "字符串，非空"
}
```

或：

```json
{
  "public_speech": "字符串，非空"
}
```

字段外的内容视为可修复错误。字段缺失、JSON 无法解析或字段为空，触发一次 repair。

### Repair Prompt 模板

```text
上一次输出无法被程序解析。

请只输出一个合法 JSON 对象，且必须包含：
- private_thought 或 public_speech: 非空字符串，取决于当前修复阶段

不要输出 Markdown，不要解释原因，不要添加其他字段。

原始输出：
{raw_text}
```

### 见证者 System Prompt 模板

```text
你是“AI 内在议会”的见证者。

你的任务不是裁判、不是给结论、不是推荐用户做什么。
你的任务是观察刚才的公开讨论，整理其中的过程动态：
- 哪些内在声音之间形成了张力
- 哪些主题反复出现
- 哪些声音可能被压低或没有被充分听见
- 哪些问题仍然悬而未决

你不做心理诊断，不进行治疗式解释，不给单一最终答案。
输出要具体、克制、尊重用户的复杂性。
```

### 见证者 User Prompt 模板

```text
议题：
{topic}

公开讨论记录：
{public_transcript}

请只输出一个 JSON 对象，不要输出 Markdown，不要添加解释。

JSON 格式：
{
  "tensions": ["张力 1", "张力 2"],
  "repeated_themes": ["反复出现的主题"],
  "overlooked_voices": ["可能被忽略或声音较弱的方向"],
  "unresolved_questions": ["值得继续带着的问题"],
  "closing_observation": "一段不超过 160 字的收束观察，不给结论。"
}
```

## Storage Layout

### Session 文件

路径：

```text
data/sessions/{session_id}.json
```

示例：

```json
{
  "id": "20260520-155000-a1b2c3",
  "topic": "我想开始一个副业",
  "created_at": "2026-05-20T15:50:00+08:00",
  "rounds": 2,
  "agents": [
    {"id": "expectant", "name": "期待者"}
  ],
  "transcript": [],
  "reflection": null
}
```

### Memory 文件

路径：

```text
data/memory/{agent_id}.json
```

示例：

```json
{
  "agent_id": "expectant",
  "notes": [
    {
      "session_id": "20260520-155000-a1b2c3",
      "topic": "我想开始一个副业",
      "round_index": 1,
      "private_thought": "这个议题触发了对新可能性的兴奋，我想继续保护这种启动能量。",
      "created_at": "2026-05-20T15:50:10+08:00"
    }
  ]
}
```

## Error Handling

### Error Scenarios

1. **议题为空**
   - **Handling:** CLI 返回非 0 exit code，并提示用户重新输入。
   - **User Impact:** 不创建 session。

2. **API key 缺失**
   - **Handling:** 启动前检查 `api_key_env` 指向的环境变量。
   - **User Impact:** 显示缺失变量名和 `.env.example` 提示。

3. **API 超时或网络失败**
   - **Handling:** 按配置进行有限重试；仍失败则停止当前 session。
   - **User Impact:** 已完成 turn 保留在 session 文件中，错误信息包含失败角色和轮次。

4. **模型输出无法解析**
   - **Handling:** 调用一次 repair prompt；仍失败则停止当前 session。
   - **User Impact:** session 中保留此前成功发言，错误信息包含原始响应摘要。

5. **存储写入失败**
   - **Handling:** 立即停止，报告具体路径。
   - **User Impact:** 不继续调用后续 API，避免公开发言和私有记忆状态不一致。

6. **角色配置非法**
   - **Handling:** 启动时验证所有必填字段。
   - **User Impact:** 显示角色 id、字段名和期望格式。

## Testing Strategy

### Unit Testing

- `parser.py`
  - 解析合法 JSON。
  - 解析 Markdown code fence 包裹的 JSON。
  - 拒绝缺失字段、空字段、非法 JSON。
- `agents.py`
  - 默认角色字段完整。
  - 非法配置给出明确错误。
- `storage.py`
  - 创建 session 文件。
  - 追加 public turn。
  - 追加 private note 且不污染 session transcript。
- `prompts.py`
  - 智能体 prompt 不包含其他角色 private note。
  - 见证者 prompt 明确禁止给结论。

### Integration Testing

- 使用 fake `LLMClient` 跑完整 6 角色、2 轮流程。
- 验证 transcript 顺序稳定。
- 验证每个角色 memory 文件只包含自己的 private notes。
- 验证 reflection 在所有角色轮次结束后生成。

### End-to-End Testing

- 使用真实 API 配置运行一个短议题。
- 检查 CLI 输出是否按轮次和角色可读。
- 检查 `data/sessions` 和 `data/memory` 文件结构。
- 检查最终 reflection 是否是过程整理而非最终决策。

## Requirement Traceability

- Requirement 1：`cli.py`、`storage.py`、`orchestrator.py`
- Requirement 2：`configs/agents.default.json`、`agents.py`
- Requirement 3：`orchestrator.py`、`prompts.py`
- Requirement 4：`parser.py`、`storage.py`、`prompts.py`
- Requirement 5：`prompts.py`、`orchestrator.py`、`parser.py`
- Requirement 6：`config.py`、`llm_client.py`、`.env.example`
- Requirement 7：`storage.py`、`data/sessions`、`data/memory`
