# AI 内在议会

一个基于在线 LLM API 的轻量 CLI 原型。用户输入一个议题后，系统召集多个代表不同内在方向的角色依次发言，重点呈现动力、需求、顾虑和张力的碰撞过程，而不是给出单一结论。

## 当前范围

- 默认 6 个角色：期待者、享乐者、未来者、现实者、焦虑者、照顾者。
- 默认 2 轮顺序讨论。
- 每个角色先生成 `private_thought` 私有内心草稿，再基于草稿生成 `public_speech`。
- `private_thought` 只保存到该角色自己的本地记忆文件。
- `public_speech` 进入公开会话记录。
- 每轮角色发言结束后，用户可以输入一段公开发言，后续角色和见证者都能看到。
- 最后由“见证者”整理张力、反复主题、被忽略的声音和未决问题。

这不是心理治疗、诊断或医疗建议工具。

## 配置

复制 `.env.example` 为 `.env`，然后手动填入你的在线 API 配置：

```powershell
Copy-Item ".env.example" ".env"
```

最常用的是这三项：

```text
INNER_COUNCIL_API_KEY=你的 API key
INNER_COUNCIL_MODEL=gpt-4.1-mini
INNER_COUNCIL_BASE_URL=https://api.openai.com/v1
```

默认程序会从 `.env` 自动读取这些变量。若服务商兼容 OpenAI Chat Completions，可以把 `INNER_COUNCIL_BASE_URL` 改成对应地址。

可选配置：

- `INNER_COUNCIL_API_KEY_ENV`
- `INNER_COUNCIL_TIMEOUT_SECONDS`
- `INNER_COUNCIL_RETRY_COUNT`
- `INNER_COUNCIL_DEFAULT_ROUNDS`
- `INNER_COUNCIL_AGENTS_PATH`
- `INNER_COUNCIL_PROMPTS_PATH`
- `INNER_COUNCIL_DATA_DIR`

`configs/config.example.json` 仍可作为 JSON 配置示例使用；命令行参数优先级最高，其次是 `.env`，再其次是 JSON 配置和默认值。

不要把真实 API key 写入仓库文件。

## 运行

```powershell
$env:PYTHONPATH = "src"
python -m inner_council --topic "我想开始一个副业"
```

也可以交互式输入议题：

```powershell
$env:PYTHONPATH = "src"
python -m inner_council
```

覆盖轮数：

```powershell
python -m inner_council --rounds 1 --topic "我想恢复运动"
```

指定自定义提示词文件：

```powershell
python -m inner_council --prompts "configs/prompts.local.json" --topic "我想开始一个副业"
```

默认每轮结束后会提示你输入公开发言；直接回车会跳过。关闭用户插话：

```powershell
python -m inner_council --no-user-turns --topic "我想开始一个副业"
```

## 调整提示词

默认提示词在：

[configs/prompts.default.json](</C:/Users/abget/Documents/ai议会/configs/prompts.default.json>)

你可以直接修改它，也可以复制一份：

```powershell
Copy-Item "configs/prompts.default.json" "configs/prompts.local.json"
```

然后在 `.env` 中指定：

```text
INNER_COUNCIL_PROMPTS_PATH=configs/prompts.local.json
```

可用模板变量包括：

- `{topic}`
- `{round_index}`
- `{total_rounds}`
- `{agent_name}`
- `{agent_core_drive}`
- `{agent_protected_need}`
- `{agent_fear}`
- `{agent_speaking_style}`
- `{agent_responsibility}`
- `{agent_boundaries}`
- `{own_memory}`
- `{public_transcript}`
- `{context_stream}`，包含公开会议记录和当前角色自己的私有思考
- `{private_thought}`，只用于公开发言模板
- `{raw_text}`，只用于修复模板

提示词配置使用标准 message list 格式。每个阶段都包含一个 `messages` 数组，数组元素只使用 `role` 和 `content`：

```json
{
  "private_thought": {
    "messages": [
      {"role": "system", "content": "..."},
      {"role": "user", "content": "..."}
    ]
  }
}
```

提示词文件使用 Python `str.format` 渲染。如果你要在提示词里写字面量 JSON 大括号，请使用双大括号：`{{` 和 `}}`。

## 数据位置

默认数据目录是 `data/`：

- `data/sessions/*.json`：公开 transcript 和见证者整理。
- `data/memory/*.json`：每个角色自己的私有状态摘要。

这些运行数据默认被 `.gitignore` 忽略。

## 在线 API 隐私边界

程序会把当前议题、公开发言历史、用户公开发言、当前角色设定，以及当前角色自己的私有记忆发送给配置的在线 API。程序不会把其他角色的私有记忆发送给当前角色，也不会把私有记忆写入公开会话文件。

## 测试

测试使用 fake client，不调用真实在线 API：

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests
```
