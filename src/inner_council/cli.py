from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .agents import AgentConfigError, load_agents
from .config import ConfigError, load_config
from .llm_client import LLMClientError, OpenAICompatibleClient
from .orchestrator import OrchestrationError, run_session
from .prompts import PromptConfigError, load_prompt_set
from .storage import JsonStorage, StorageError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AI 内在议会 v0.1")
    parser.add_argument("--topic", help="本次议会讨论的议题")
    parser.add_argument("--rounds", type=int, help="讨论轮数，默认读取配置")
    parser.add_argument("--config", type=Path, help="配置文件路径")
    parser.add_argument("--agents", type=Path, help="角色配置文件路径")
    parser.add_argument("--prompts", type=Path, help="提示词配置文件路径")
    parser.add_argument("--model", help="覆盖配置中的模型名称")
    parser.add_argument("--base-url", help="覆盖配置中的 API base URL")
    parser.add_argument("--api-key-env", help="覆盖配置中的 API key 环境变量名")
    parser.add_argument(
        "--no-user-turns",
        action="store_true",
        help="关闭每轮结束后的用户公开发言输入",
    )
    args = parser.parse_args(argv)

    topic = args.topic
    if topic is None:
        topic = input("请输入议题：").strip()

    try:
        config = load_config(
            args.config,
            model=args.model,
            base_url=args.base_url,
            api_key_env=args.api_key_env,
            agents_path=args.agents,
            prompts_path=args.prompts,
        )
        rounds = args.rounds or config.default_rounds
        agents = load_agents(config.agents_path)
        prompt_set = load_prompt_set(config.prompts_path)
        storage = JsonStorage(config.data_dir)
        client = OpenAICompatibleClient(config)
        session = run_session(
            topic=topic,
            rounds=rounds,
            agents=agents,
            storage=storage,
            client=client,
            prompt_set=prompt_set,
            progress=lambda message: print(message, file=sys.stderr),
            user_input=None if args.no_user_turns else _prompt_user_turn,
        )
    except (
        AgentConfigError,
        ConfigError,
        LLMClientError,
        OrchestrationError,
        PromptConfigError,
        StorageError,
        ValueError,
    ) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1

    _print_session(session, config.data_dir)
    return 0


def _print_session(session, data_dir: Path) -> None:
    print(f"\n# AI 内在议会：{session.topic}\n")
    for turn in session.transcript:
        print(f"## 第 {turn.round_index} 轮 - {turn.agent_name}")
        print(turn.public_speech)
        print()

    if session.reflection is not None:
        print("## 见证者整理")
        _print_list("主要张力", session.reflection.tensions)
        _print_list("反复主题", session.reflection.repeated_themes)
        _print_list("可能被忽略的声音", session.reflection.overlooked_voices)
        _print_list("悬而未决的问题", session.reflection.unresolved_questions)
        print(f"收束观察：{session.reflection.closing_observation}")
        print()

    print(f"会话已保存：{data_dir / 'sessions' / (session.id + '.json')}")


def _print_list(title: str, items: list[str]) -> None:
    print(f"{title}：")
    if not items:
        print("- 暂无")
        return
    for item in items:
        print(f"- {item}")


def _prompt_user_turn(round_index: int, session) -> str | None:
    print(
        f"\n第 {round_index} 轮角色发言结束。你可以输入一段公开发言，"
        "直接回车则跳过：",
        file=sys.stderr,
    )
    return input("> ").strip()
