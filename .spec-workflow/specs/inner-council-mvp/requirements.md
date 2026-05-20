# Requirements Document

## Introduction

AI 内在议会 v0.1 是一个基于在线 LLM API 的多智能体讨论原型。用户输入一个议题后，系统召集一组代表不同内在方向的角色，按轮次依次生成私有状态摘要和公开发言。产品重点不是给出最优结论，而是让动力、期待、焦虑、享乐、现实感、照顾需求等不同声音在同一议题下充分表达、回应和碰撞。

v0.1 目标是验证核心体验：用户是否能通过多声部讨论提前看见自己容易忽略的感受、需求、动力和矛盾。实现应保持简单，优先 CLI 原型和文件持久化，不引入复杂前端、数据库或工作流编排框架。

## Alignment with Product Vision

当前项目尚未建立 steering 文档。本需求基于用户在对话中明确的产品方向：

- 产品定位为“AI 内在议会”，不是结论导向的决策器。
- 讨论价值在于呈现不同内在声音的互动过程，而不是快速收敛。
- 智能体代表不同心理方向，既包括动力、期待、长期目标，也包括放松、焦虑、现实约束、边界需求等复杂面向。
- 采用在线 API 路线，允许同一个模型通过不同角色提示词多次调用来模拟多智能体。
- 私有内容应是可控的“内心草稿”，用于角色连续性和发言准备；公开发言阶段不再保存额外思考过程。

## Requirements

### Requirement 1: 议题输入与会话创建

**User Story:** As a user, I want to input a personal topic and start an inner council session, so that different inner voices can discuss the topic in a structured way.

#### Acceptance Criteria

1. WHEN the user starts a session THEN the system SHALL request or accept one topic text as the session议题.
2. WHEN a topic is provided THEN the system SHALL create a unique session record containing the topic, timestamp, selected agents, rounds, and public transcript.
3. IF the topic is empty or only whitespace THEN the system SHALL reject it with a clear validation message.
4. WHEN the session is created THEN the system SHALL use a default round count of 2 unless configuration specifies another value.

### Requirement 2: 默认内在角色配置

**User Story:** As a user, I want the system to provide a balanced default set of inner roles, so that I can immediately experience multi-perspective discussion without writing prompts first.

#### Acceptance Criteria

1. WHEN no custom agent configuration is supplied THEN the system SHALL load default agents for 期待者, 享乐者, 未来者, 现实者, 焦虑者, and 照顾者.
2. EACH default agent SHALL define name, core drive, fear or protected need, speaking style, and discussion responsibility.
3. EACH default agent SHALL be instructed to faithfully represent its own direction instead of trying to be balanced or conclusive.
4. IF an agent configuration is invalid THEN the system SHALL report which agent and field failed validation.

### Requirement 3: 顺序多轮公开讨论

**User Story:** As a user, I want agents to speak one by one across multiple rounds, so that I can observe how different inner voices respond to each other over time.

#### Acceptance Criteria

1. WHEN a discussion round starts THEN the system SHALL call each agent in a deterministic order.
2. WHEN an agent is called THEN the system SHALL provide the current topic, the agent profile, that agent's private memory summary, and the public transcript so far.
3. WHEN an agent responds THEN the system SHALL append only its public speech to the public transcript.
4. IF an agent is not the first speaker THEN it SHALL be able to reference previous public speeches in the same session.
5. WHEN all configured rounds finish THEN the system SHALL preserve the full public transcript in session storage.

### Requirement 4: 私有状态摘要与公开发言隔离

**User Story:** As a user, I want each agent to maintain private state separately from public speech, so that the council can simulate internal continuity without exposing every internal note to other agents.

#### Acceptance Criteria

1. WHEN an agent takes a turn THEN the system SHALL first request structured private output containing `private_thought`.
2. WHEN `private_thought` is received THEN the system SHALL store it only in that agent's private memory record.
3. WHEN private thought is stored THEN the system SHALL request a separate public output containing `public_speech`.
4. WHEN later agents are called THEN the system SHALL NOT include other agents' private thoughts in their context.
5. WHEN public transcript is displayed THEN the system SHALL show only agent names, round numbers, and `public_speech`.
6. IF either model output cannot be parsed into the required structure THEN the system SHALL retry once with a repair prompt before failing the agent turn.

### Requirement 5: 非结论导向的过程整理

**User Story:** As a user, I want a final process reflection instead of a forced recommendation, so that the discussion remains focused on inner dynamics rather than premature decisions.

#### Acceptance Criteria

1. WHEN all agent rounds complete THEN the system SHALL generate a process reflection.
2. The process reflection SHALL identify prominent tensions, repeated themes, overlooked voices, and unresolved questions.
3. The process reflection SHALL NOT present a single final decision as the main output.
4. The process reflection MAY include gentle prompts for further self-observation, but SHALL avoid medical, therapeutic, or diagnostic claims.
5. IF the user explicitly asks for a decision in a later version THEN that behavior SHALL be implemented as a separate mode, not the default v0.1 flow.

### Requirement 6: 在线 API 配置

**User Story:** As a developer, I want model provider settings to be configurable, so that the prototype can run against an online LLM API without hardcoding credentials or vendor-specific logic throughout the codebase.

#### Acceptance Criteria

1. WHEN the application starts THEN it SHALL read API configuration from environment variables or a local config file that does not contain secrets by default.
2. The system SHALL support at minimum provider name, model name, base URL if applicable, API key environment variable name, timeout, and retry count.
3. The system SHALL isolate provider-specific API calls behind a small client interface.
4. The system SHALL NOT commit real API keys, tokens, or user secrets into repository files.
5. IF required API configuration is missing THEN the system SHALL fail before starting a session and explain which value is missing.

### Requirement 7: 本地持久化与可检查记录

**User Story:** As a developer, I want session and memory data stored in simple local files, so that the prototype remains inspectable and easy to debug.

#### Acceptance Criteria

1. WHEN a session runs THEN the system SHALL persist public transcript data under a session-specific file.
2. WHEN an agent updates private memory THEN the system SHALL persist that agent's memory separately from public transcripts.
3. The system SHALL use structured file formats such as JSON or Markdown with clear naming.
4. IF persistence fails THEN the system SHALL report the failed path and stop cleanly without silently losing data.
5. The system SHALL keep storage simple in v0.1 and SHALL NOT require a database.

## Non-Functional Requirements

### Code Architecture and Modularity

- **Single Responsibility Principle**: Separate CLI interaction, agent orchestration, prompt construction, API client, parsing, and persistence.
- **Modular Design**: Keep agent profiles and prompt templates data-driven where practical.
- **Dependency Management**: Use minimal dependencies; avoid adopting a full multi-agent framework for v0.1 unless a concrete need appears.
- **Clear Interfaces**: Define explicit contracts for model client input/output, agent turn output, and persistence records.

### Performance

- A 6-agent, 2-round session SHOULD complete with predictable sequential calls and visible progress messages.
- The system SHOULD avoid sending unbounded transcript history by preparing for later summarization, but v0.1 MAY keep full history while sessions are short.
- API timeout and retry behavior SHALL be configurable.

### Security

- API keys SHALL be read from environment variables or ignored local config files, not hardcoded.
- Private notes SHALL remain local to their owning agent and SHALL NOT be included in public transcript exports.
- User topics and generated session records SHALL be stored locally only unless the configured online API receives them for generation.
- Documentation SHALL make clear that online API usage sends relevant prompt context to the provider.

### Reliability

- Model responses SHALL be validated before being persisted.
- Parse failures SHALL use a bounded retry strategy.
- Interrupted sessions SHOULD leave already completed turns readable from local storage.
- Errors SHALL be explicit enough for a developer to reproduce the failing stage.

### Usability

- The first run SHOULD work with defaults after API configuration is provided.
- Output SHOULD make the discussion process easy to scan by round and agent.
- The application SHALL avoid framing itself as therapy, diagnosis, or mental health treatment.
- The default product language SHALL support Simplified Chinese.

## Explicit Non-Goals for v0.1

- No web UI.
- No user account system.
- No database.
- No autonomous background tasks.
- No goal of optimizing for a final answer or winner.
- No claim of psychological diagnosis or treatment.
- No complex plugin marketplace or arbitrary agent runtime.
