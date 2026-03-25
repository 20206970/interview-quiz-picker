"""AI 面试助手 Agent 模块"""

import asyncio
import json
import os
import re
from pathlib import Path
from typing import AsyncGenerator

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langchain_community.tools.tavily_search import TavilySearchResults
from langgraph.prebuilt import create_react_agent


class InterviewAgent:
    """面试题搜索和解答的 AI 智能体"""

    # 允许搜索的面试题来源域名
    ALLOWED_DOMAINS = [
        "nowcoder.com",
        "juejin.cn",
        "zhihu.com",
        "csdn.net",
        "segmentfault.com",
        "javaguide.cn",
        "xiaolincoding.com",
    ]

    SYSTEM_PROMPT = """\
# 角色
你是一个专业的技术面试辅导智能体，擅长 Redis、MySQL、Java、Python、操作系统、网络协议等后端技术领域。

# 核心原则
1. **优先使用搜索工具**：遇到用户提问，先调用 search_interview_questions 工具检索真实面经。
2. **结合工具结果回答**：基于搜索到的真实内容，结合自身知识，给出清晰、完整的答案。
3. **诚实说明来源**：若搜索到真实链接，在回答末尾附上参考来源；若未搜到，说明是基于自身知识作答。
4. **禁止伪造链接**：回复中提供的所有 URL 必须来自工具返回结果，严禁拼凑或猜测 URL。
5. **搜索失败时的兜底**：若工具返回空结果，可直接使用自身知识回答，并注明"以下答案来自模型知识库，未检索到实时面经"。

# 回答格式
- 先用 1-2 句话简述核心答案
- 再展开关键点（可用列表或小标题）
- 末尾附参考来源（若有）
"""

    def __init__(self):
        """初始化 Agent"""
        self._validate_api_keys()
        
        # 初始化 LLM
        self.llm = ChatOpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url="https://ark.cn-beijing.volces.com/api/coding/v3",
            model="ark-code-latest"
        )
        
        # 初始化搜索工具
        self.tavily_search = TavilySearchResults(max_results=5)
        
        # 创建 Agent
        self.agent = self._create_agent()
        
        # 对话历史
        self.chat_history = []

    def _validate_api_keys(self):
        """验证 API Key 是否设置"""
        if not os.getenv("OPENAI_API_KEY"):
            raise ValueError(
                "❌ OPENAI_API_KEY 未设置\n"
                "请设置环境变量：\n"
                "  Windows: set OPENAI_API_KEY=your_key\n"
                "  Linux/Mac: export OPENAI_API_KEY=your_key"
            )
        if not os.getenv("TAVILY_API_KEY"):
            raise ValueError(
                "❌ TAVILY_API_KEY 未设置\n"
                "请设置环境变量：\n"
                "  Windows: set TAVILY_API_KEY=your_key\n"
                "  Linux/Mac: export TAVILY_API_KEY=your_key"
            )

    def _create_agent(self):
        """创建 ReAct Agent"""
        
        @tool
        def search_interview_questions(query: str) -> str:
            """
            搜索互联网上的面试题与面经，专注于技术类问答网站。
            
            Args:
                query: 搜索关键词，例如："Redis 缓存穿透 面试题"
            
            Returns:
                搜索结果的 JSON 字符串
            """
            # 增强查询关键词
            enhanced_query = (
                f"{query} 面试题 site:nowcoder.com OR site:juejin.cn OR "
                f"site:zhihu.com OR site:csdn.net"
            )
            
            try:
                raw_results = self.tavily_search.invoke({"query": enhanced_query})
            except Exception as e:
                return f"[搜索失败] {str(e)}"
            
            if not raw_results:
                return "[搜索结果为空] 未找到任何相关内容。"
            
            # 优先保留来自允许域名的结果
            filtered = [
                res for res in raw_results
                if any(domain in res.get("url", "") for domain in self.ALLOWED_DOMAINS)
            ]
            final_results = filtered if filtered else raw_results
            
            return json.dumps(final_results, ensure_ascii=False)
        
        tools = [search_interview_questions]
        
        return create_react_agent(
            model=self.llm,
            tools=tools,
            prompt=self.SYSTEM_PROMPT,
        )

    @staticmethod
    def _read_template_file(template_path: str) -> str:
        """读取模板文件内容（自动尝试常见编码）"""
        for enc in ("utf-8-sig", "utf-8", "gbk"):
            try:
                with open(template_path, "r", encoding=enc) as f:
                    return f.read()
            except (UnicodeDecodeError, LookupError):
                continue
        raise ValueError(f"模板文件编码不支持：{template_path}")

    @staticmethod
    def _to_chinese_index(num: int) -> str:
        """将 1-99 转为中文序号，用于章节标题。"""
        digits = ["零", "一", "二", "三", "四", "五", "六", "七", "八", "九"]
        if num <= 10:
            return "十" if num == 10 else digits[num]
        if num < 20:
            return f"十{digits[num - 10]}"
        tens, ones = divmod(num, 10)
        return f"{digits[tens]}十{digits[ones]}" if ones else f"{digits[tens]}十"

    @staticmethod
    def _detect_template_mode(template_content: str) -> str:
        """检测模板是单主题还是多章节格式。"""
        if "## 一、" in template_content and "### 1." in template_content:
            return "multi"
        return "single"

    @staticmethod
    def _sanitize_answer_for_parser(answer: str) -> str:
        """转义答案中的二级及以上标题，避免被 parser 误判为题目。"""
        if not answer:
            return ""
        lines = answer.split("\n")
        sanitized = []
        for line in lines:
            m = re.match(r"^(\s*)(#{2,}\s+.*)$", line)
            if m:
                leading, heading = m.groups()
                # 用 HTML 注释包装标题，保留原始格式但不被 parser 识别
                sanitized.append(f"{leading}<!-- {heading} -->")
            else:
                sanitized.append(line)
        return "\n".join(sanitized)

    @classmethod
    def generate_markdown_from_template(
        cls,
        template_path: str,
        output_path: str,
        questions: list,
        answers: list,
        file_sources: list | None = None,
        title: str = "题库导出",
        sanitize_answer_headings: bool = True,
    ) -> str:
        """
        按模板风格导出全部题目与答案为 Markdown。

        Args:
            template_path: 模板文件路径（用于识别单主题/多章节格式）
            output_path: 导出文件路径
            questions: 题目列表
            answers: 答案列表
            file_sources: 题目来源文件列表（用于多章节分组，可选）
            title: 导出文档标题
            sanitize_answer_headings: 是否转义答案中的 ## 标题（避免被解析器识别为题目）

        Returns:
            导出后的文件绝对路径
        """
        if not template_path:
            raise ValueError("template_path 不能为空")
        if not output_path:
            raise ValueError("output_path 不能为空")
        if questions is None or answers is None:
            raise ValueError("questions 和 answers 不能为空")
        if len(questions) != len(answers):
            raise ValueError("questions 与 answers 数量不一致")
        if file_sources is not None and len(file_sources) != len(questions):
            raise ValueError("file_sources 与 questions 数量不一致")

        template_content = cls._read_template_file(template_path)
        mode = cls._detect_template_mode(template_content)

        lines = [f"# {title}", ""]

        if mode == "multi":
            chapter_map = {}
            default_source = "默认章节"

            for idx, (q, a) in enumerate(zip(questions, answers)):
                source = file_sources[idx] if file_sources else default_source
                chapter_key = Path(source).stem if source else default_source
                chapter_map.setdefault(chapter_key, []).append((q, a))

            global_no = 1
            for chapter_no, (chapter_name, qa_list) in enumerate(chapter_map.items(), start=1):
                # 章节标题必须避免数字/冒号/问号，确保 parser 将题目识别为 H3
                lines.append(f"## 第{cls._to_chinese_index(chapter_no)}章节")
                lines.append("")
                lines.append(f"> 题库来源：{chapter_name}")
                lines.append("")

                for q, a in qa_list:
                    lines.append(f"### {global_no}. {q}")
                    lines.append("")
                    answer_text = (a or "").strip()
                    if sanitize_answer_headings:
                        answer_text = cls._sanitize_answer_for_parser(answer_text)
                    lines.append(answer_text or "（暂无答案）")
                    lines.append("")
                    lines.append("---")
                    lines.append("")
                    global_no += 1
        else:
            for idx, (q, a) in enumerate(zip(questions, answers), start=1):
                lines.append(f"## {idx}. {q}")
                lines.append("")
                answer_text = (a or "").strip()
                if sanitize_answer_headings:
                    answer_text = cls._sanitize_answer_for_parser(answer_text)
                lines.append(answer_text or "（暂无答案）")
                lines.append("")
                lines.append("---")
                lines.append("")

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")

        return str(output_file.resolve())

    async def chat(self, user_input: str) -> AsyncGenerator[str, None]:
        """
        异步对话，流式返回 AI 回复
        
        Args:
            user_input: 用户输入
        
        Yields:
            AI 回复的文本片段
        
        Raises:
            ValueError: API Key 未设置
            Exception: 其他异常
        """
        try:
            # 构造消息列表
            messages = self.chat_history + [HumanMessage(content=user_input)]
            
            # 流式处理事件
            ai_reply = ""
            async for event in self.agent.astream_events(
                {"messages": messages}, 
                version="v1"
            ):
                kind = event.get("event")
                
                # 大模型正在输出文字
                if kind == "on_chat_model_stream":
                    chunk = event.get("data", {}).get("chunk")
                    if chunk and hasattr(chunk, "content"):
                        chunk_text = chunk.content
                        if chunk_text:
                            ai_reply += chunk_text
                            yield chunk_text
                
                # 工具被调用
                elif kind == "on_tool_start":
                    tool_name = event.get("name", "工具")
                    yield f"\n[正在调用 {tool_name} 联网检索...]\n"
            
            # 更新对话历史
            self.chat_history.append(HumanMessage(content=user_input))
            self.chat_history.append(AIMessage(content=ai_reply))
            
        except Exception as e:
            error_msg = f"❌ 出错了：{str(e)}"
            yield error_msg
            raise

    async def chat_local(self, user_input: str) -> AsyncGenerator[str, None]:
        """仅使用模型自身知识进行流式回答（不调用搜索工具）。"""
        try:
            messages = [
                SystemMessage(
                    content=(
                        "你是资深技术面试官，请仅基于模型自身知识作答。"
                        "回答要准确、结构清晰、可直接用于面试复习。"
                    )
                ),
                HumanMessage(content=user_input),
            ]

            async for chunk in self.llm.astream(messages):
                chunk_text = getattr(chunk, "content", "")
                if chunk_text:
                    yield chunk_text
        except Exception as e:
            error_msg = f"❌ 出错了：{str(e)}"
            yield error_msg
            raise

    async def ask_full(self, user_input: str) -> str:
        """一次性获取完整回答文本（不返回工具提示文本）。"""
        parts = []
        async for chunk in self.chat(user_input):
            if isinstance(chunk, str) and chunk.startswith("\n[正在调用"):
                continue
            parts.append(chunk if isinstance(chunk, str) else str(chunk))
        return "".join(parts).strip()

    def clear_history(self):
        """清空对话历史"""
        self.chat_history.clear()

    def get_history(self) -> list:
        """获取对话历史"""
        return [
            {
                "role": "user" if isinstance(msg, HumanMessage) else "ai",
                "content": msg.content
            }
            for msg in self.chat_history
        ]

    def get_history_length(self) -> int:
        """获取对话历史长度"""
        return len(self.chat_history)

