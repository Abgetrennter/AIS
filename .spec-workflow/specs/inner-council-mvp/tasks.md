# Tasks Document

- [x] 1. 建立项目骨架与运行配置
  - Files: `src/inner_council/__init__.py`, `src/inner_council/__main__.py`, `src/inner_council/models.py`, `src/inner_council/config.py`, `configs/config.example.json`, `.env.example`, `.gitignore`
  - 创建 Python `src` 布局、核心 dataclass、配置读取和 API key 解析。
  - _Leverage: `.spec-workflow/specs/inner-council-mvp/design.md`_
  - _Requirements: 1.1, 1.4, 6.1, 6.2, 6.4, 6.5_
  - _Prompt: Role: Python CLI engineer | Task: Implement the project skeleton and configuration layer for spec inner-council-mvp using only standard library where practical | Restrictions: Do not hardcode secrets, do not introduce unnecessary dependencies, keep modules single-purpose | Success: Config can be loaded from defaults/config file/CLI overrides and missing API key fails clearly_

- [x] 2. 实现默认角色配置加载与验证
  - Files: `src/inner_council/agents.py`, `configs/agents.default.json`
  - 提供 6 个默认内在角色，并验证必填字段和字段类型。
  - _Leverage: `src/inner_council/models.py`_
  - _Requirements: 2.1, 2.2, 2.3, 2.4_
  - _Prompt: Role: Python domain modeling engineer | Task: Implement default agent loading and validation for six inner council voices | Restrictions: Keep agent definitions data-driven, do not bury large role data in orchestration code | Success: Defaults load without custom config and invalid configs report the exact agent/field_

- [x] 3. 实现提示词构建与结构化输出解析
  - Files: `src/inner_council/prompts.py`, `src/inner_council/parser.py`
  - 实现智能体、修复、见证者提示词；解析 JSON/code fence 输出并验证字段。
  - _Leverage: Prompt Protocol in `design.md`_
  - _Requirements: 3.2, 4.1, 4.5, 5.1, 5.2, 5.3, 5.4_
  - _Prompt: Role: LLM application engineer | Task: Implement prompt builders and strict output parsing for agent turns and process reflection | Restrictions: Do not request hidden chain-of-thought, do not let prompts become conclusion-oriented | Success: Prompts separate public/private context and parsers reject malformed outputs predictably_

- [x] 4. 实现本地文件存储
  - Files: `src/inner_council/storage.py`
  - 创建 session、追加公开发言、追加私有笔记、保存过程整理。
  - _Leverage: Storage Layout in `design.md`_
  - _Requirements: 1.2, 3.5, 4.2, 4.3, 4.4, 7.1, 7.2, 7.3, 7.4, 7.5_
  - _Prompt: Role: Python persistence engineer | Task: Implement inspectable JSON file storage for sessions and private memories | Restrictions: Keep private notes outside public transcript, fail explicitly on write errors | Success: Each completed turn is persisted immediately and private memory remains agent-scoped_

- [x] 5. 实现在线 API 客户端
  - Files: `src/inner_council/llm_client.py`
  - 实现 OpenAI-compatible Chat Completions 客户端、超时和有限重试。
  - _Leverage: `src/inner_council/config.py`_
  - _Requirements: 6.1, 6.2, 6.3, Reliability_
  - _Prompt: Role: API integration engineer | Task: Implement a minimal online LLM client behind a small interface | Restrictions: Use environment-sourced API keys only, keep provider-specific logic isolated | Success: Client accepts message lists and returns assistant content with clear errors_

- [x] 6. 实现议会编排流程与 CLI
  - Files: `src/inner_council/orchestrator.py`, `src/inner_council/cli.py`
  - 按角色顺序执行多轮讨论，处理一次 repair，生成见证者整理并打印结果。
  - _Leverage: `prompts.py`, `parser.py`, `storage.py`, `llm_client.py`_
  - _Requirements: 1.1, 1.3, 3.1, 3.3, 3.4, 5.1, 5.2, 5.3_
  - _Prompt: Role: Python orchestration engineer | Task: Implement the sequential inner council runtime and CLI interface | Restrictions: Do not introduce web UI or database, do not leak other agents' private notes | Success: A topic can run through configured rounds, print public transcript, and save session/reflection_

- [x] 7. 添加基础测试与假客户端集成测试
  - Files: `tests/test_parser.py`, `tests/test_agents.py`, `tests/test_storage.py`, `tests/test_orchestrator.py`
  - 使用 `unittest` 和 fake LLM client 验证核心行为。
  - _Leverage: Testing Strategy in `design.md`_
  - _Requirements: All_
  - _Prompt: Role: QA engineer | Task: Add focused unit and integration tests for parser, agents, storage, and orchestration | Restrictions: Do not call real online APIs in tests | Success: Tests pass locally and verify private/public separation_

- [x] 8. 补充使用说明并完成最终验证
  - Files: `README.md`
  - 说明配置、运行命令、数据保存位置和在线 API 隐私边界。
  - _Leverage: Requirements security and usability sections_
  - _Requirements: 6.4, Security, Usability_
  - _Prompt: Role: Technical writer | Task: Document how to configure and run the v0.1 CLI prototype | Restrictions: Do not imply therapy/diagnosis, do not include real API keys | Success: A developer can run tests and start a real session after setting API config_
