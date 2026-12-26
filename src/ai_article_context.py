"""Bilingual analysis attached only to the exact two official reports it discusses."""

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class Comparison:
    current: str
    previous: str
    current_terms: tuple[str, ...]
    previous_terms: tuple[str, ...]
    en: tuple[str, str]
    zh: tuple[str, str]
    edited_at: datetime = datetime(2026, 12, 20, 10, 10, tzinfo=timezone.utc)


# Require the original URLs AND supporting details in the archive. A related
# headline, a syndication or a similarly named model is insufficient.
DECEMBER_UPDATE = datetime(2026, 12, 26, 2, 4, tzinfo=timezone.utc)
COMPARISONS = (
    Comparison(
        "https://www.amd.com/en/blogs/2026/run-deepseek-v4-1-flash-ryzen-ai-max-pro-400-agentic-pcs.html",
        "https://www.amd.com/en/blogs/2026/deepseek-v4-1-flash-1m-context-on-amd-instinct-mi355x-gpus.html",
        ("DeepSeek V4.1 Flash 1214", "192GB"), ("MI355X", "1M-token"),
        ("How much of the DeepSeek result carries over to a PC?",
         "AMD and Sciforium ran DeepSeek V4.1 Flash with a million tokens of context on Instinct MI355X GPUs. "
         "AMD’s Ryzen AI Max PRO 400 announcement puts the 1214 release on a PC with up to 192 GB of unified memory. "
         "That memory figure alone cannot tell you whether a million-token codebase will fit. "
         "For a local coding assistant, measure how much of your repository it can hold while still answering at a usable speed."),
        ("在个人电脑上跑 DeepSeek，也能读下百万个词元吗？",
         "AMD 与 Sciforium 在 Instinct MI355X 服务器上验证了 DeepSeek V4.1 Flash 的百万词元上下文。"
         "这次 AMD 让 1214 版在搭载 Ryzen AI Max PRO 400 的个人电脑上运行，统一内存最高 192 GB。"
         "单凭内存容量，推不出电脑也能一次读下百万个词元。想在本地用它写代码，值得实测的是，保持可接受的响应速度时，模型能同时读进多少项目文件。"),
    ),
    Comparison(
        "https://www.langchain.com/blog/patterns-for-building-persistent-agents",
        "https://www.langchain.com/blog/how-we-rebuilt-langsmith-chat-into-a-persistent-agent",
        ("watch mode", "heartbeats"), ("LangSmith Engine", "Slack"),
        ("When should a persistent agent wake up?",
         "LangChain first described how LangSmith Chat could keep working toward a goal in Slack. "
         "Its guide separates two reasons to resume work. Watch mode reacts to a change, while a heartbeat checks in on a schedule. "
         "A support team could use the first to catch a new reply and the second to catch a ticket that has gone unanswered. "
         "The absence of a reply generates no message to watch."),
        ("常驻智能体什么时候该醒来？",
         "LangChain 先介绍了如何让 LangSmith Chat 在 Slack 里持续跟进任务。这次指南把两种唤醒方式讲清楚了。"
         "监听模式等变化发生，心跳机制则按时检查。拿客服工单来说，有人回复时可以立刻触发监听，但一张工单迟迟没人回复，恰好没有新消息可监听。这时就需要定时回看。"),
    ),
    Comparison(
        "https://research.google/blog/mathematical-proof-discovery-with-gemini/",
        "https://research.google/blog/advancing-science-engineering-with-antigravitys-teamwork-feature/",
        ("Gemini", "human experts"), ("Antigravity", "parallel generation"),
        ("Who did what in a mathematical proof?",
         "Google’s Antigravity report described a way to generate several lines of attack in parallel. "
         "Its new mathematics report credits both Gemini agents and human experts. "
         "To judge how much work a mathematician could delegate, look for the division of labor in each proof. "
         "Who found the key step, and who checked that it holds in every case?"),
        ("一道数学证明，关键一步是谁找到的？",
         "谷歌此前介绍了 Antigravity 如何并行探索多条解题路线。这次的数学成果则由 Gemini 智能体和人类专家共同完成。"
         "想知道数学家能把多少工作交出去，可以逐题看分工。谁找到了关键一步？又是谁验证了它在所有情形下都成立？"),
    ),
    Comparison(
        "https://openai.com/index/human-oversight-of-ai-research",
        "https://www.langchain.com/blog/how-we-built-raven-1-million-token-trajectories",
        ("research design", "comprehension"), ("raven-1", "trajectories"),
        ("Could a reviewer explain the agent’s decision?",
         "LangChain built raven-1 to cut the cost of checking long records of agent activity. "
         "OpenAI’s survey surfaced a separate difficulty. Researchers struggled to explain choices their agents had made. "
         "One practical test for a research team is to ask the reviewer to name an alternative the agent discarded and explain why. "
         "An automated score alone leaves that question open."),
        ("复核人能说清智能体为什么这样做吗？",
         "LangChain 的 raven-1 试图降低检查长篇操作记录的成本。OpenAI 的调查又发现，研究人员有时很难解释智能体替他们做出的研究选择。"
         "团队可以在复核时追问一句，智能体放弃了哪个备选方案，理由是什么？单看一个自动评分，回答不了这个问题。"),
    ),
    Comparison(
        "https://www.anthropic.com/news/expanding-safeguards-ai-research",
        "https://www.anthropic.com/news/policy-principles-embedded-evaluators",
        ("next Opus", "pretraining"), ("independent evaluators", "proposal"),
        ("Who checks whether Claude’s safeguards work?",
         "Anthropic proposed giving independent evaluators access inside AI companies. Its later announcement says the next Opus model will block AI pretraining research. "
         "That gives an evaluator a concrete question to test. How often does the safeguard stop restricted work, and how often does it interrupt unrelated research? "
         "The policy proposal itself supplies no independent test result."),
        ("谁来检验 Claude 的限制是否有效？",
         "Anthropic 此前提议让独立评估人员进驻 AI 公司，随后宣布将限制下一代 Opus 参与 AI 预训练研究。"
         "这给评估人员留下了一个具体问题。限制能拦住多少受限任务，又会误伤多少无关研究？此前的政策提案本身并没有给出独立测试结果。"),
    ),
    Comparison(
        "https://thinkingmachines.ai/news/tinkerbench",
        "https://research.meta.ai/blog/psival",
        ("TinkerBench", "20 different tasks"), ("PSIVal", "weeks"),
        ("Which agent benchmark fits the job?",
         "Meta’s PSIVal stretches personal assistant scenarios across weeks or months. TinkerBench gives agents 20 fine-tuning tasks and evaluates the models they produce. "
         "A team delegating model training can examine what each run buys for its budget. "
         "A team choosing an assistant to follow a project for months needs evidence that it can remember earlier decisions. A fine-tuning score cannot answer that."),
        ("挑选智能体，应该看哪份评测？",
         "Meta 的 PSIVal 把个人助理的使用情境拉长到数周乃至数月。TinkerBench 则让智能体完成 20 项微调任务，评估训练出来的模型。"
         "要外包模型训练，可以比较同样预算能换来多少性能提升。要找一个跟进几个月项目的助理，得看它还能否记住早先的决定，微调得分说明不了这一点。"),
    ),
    Comparison(
        "https://deepmind.google/blog/introducing-gemini-live-duplex-1-and-gemini-live-1/",
        "https://deepmind.google/blog/accurate-robust-transcription-for-real-world-audio/",
        ("Gemini Live Duplex 1", "simultaneously"), ("Transcribe Live 1", "custom vocabulary"),
        ("Can a caller correct a name mid-sentence?",
         "Google’s Gemini Transcribe Live 1 accepts custom vocabulary, useful for getting an unfamiliar name right. "
         "Gemini Live Duplex 1 can listen while speaking. A call center can test the difference by having a caller interrupt a booking confirmation to correct a name. "
         "Check both the transcript and which name ends up on the booking."),
        ("客服念错姓名时，能听见你打断它吗？",
         "谷歌此前的 Gemini Transcribe Live 1 支持自定义词表，方便识别生僻姓名。这次 Gemini Live Duplex 1 可以边说边听。"
         "呼叫中心可以让来电者在系统复述预订信息时打断它，更正姓名。验收时看两处，转写记录里有没有听对，以及订单上最后填的是哪个名字。"),
    ),
    Comparison(
        "https://research.meta.ai/blog/muse-realtime-voice",
        "https://deepmind.google/blog/introducing-gemini-live-duplex-1-and-gemini-live-1/",
        ("Muse Realtime Voice", "asynchronous delegation"), ("Gemini Live Duplex 1", "simultaneously"),
        ("Two different delays in a voice call",
         "Google highlights Gemini Live Duplex 1’s ability to listen while speaking. Meta describes Muse delegating a task to a text model while the conversation continues. "
         "Time how quickly the assistant yields when interrupted, then how long the caller waits for a completed answer. A smooth conversation can still hide a slow task."),
        ("对话接得快，事情也办得快吗？",
         "谷歌强调 Gemini Live Duplex 1 能边说边听。Meta 则介绍了 Muse 如何一边对话，一边把复杂任务交给后台的文本模型。"
         "试用时可以分别计时。打断它后，它多久停下来听你说？交代的事情又要多久才有结果？对话顺畅时，后台任务的等待时间很容易被忽略。"),
    ),
    Comparison(
        "https://openai.com/index/introducing-gpt-6-3-astra",
        "https://openai.com/index/introducing-gpt-6-2-astra-sol",
        ("GPT-6.3 Astra", "hours"), ("GPT-6.2 Astra", "API prices"),
        ("How to compare the cost of two Astra releases",
         "OpenAI emphasized fewer tokens and lower Astra API prices for GPT-6.2. GPT-6.3 adds a persistent mode that can keep working for hours. "
         "For a fair trial, give each version the same assignment and acceptance criteria. "
         "Include retries and human review time in the cost of each accepted result. A lower token price can lose its advantage over a long run."),
        ("两代 Astra，怎样算出哪一代更省钱？",
         "发布 GPT-6.2 时，OpenAI 强调减少词元消耗和下调 Astra 的 API 价格。GPT-6.3 新增的持续工作模式能运行数小时。"
         "比较两代的成本，可以给它们同一份任务和验收标准，再把重试费用、人工复核时间都算进每份合格成果的成本。任务一长，词元单价上的优势就可能被抵消。"),
    ),
    Comparison(
        "https://aws.amazon.com/blogs/machine-learning/introducing-claude-managed-agents-for-amazon-bedrock-preview/",
        "https://aws.amazon.com/blogs/machine-learning/openai-codex-on-amazon-bedrock/",
        ("Claude Managed Agents", "preview"), ("Codex", "IAM"),
        ("Who runs the agent on Bedrock?",
         "AWS’s Codex guide explains how developers can use existing IAM identities to access a coding assistant. "
         "In the Claude Managed Agents preview, AWS and Anthropic also operate the loop that decides which step comes next. "
         "When a task stalls, the practical question is which steps your team can inspect and restart itself."),
        ("在 Bedrock 上，谁负责让智能体继续运行？",
         "AWS 此前的 Codex 指南说明了开发者如何沿用已有的 IAM 身份访问编程助手。在这次 Claude Managed Agents 预览版里，判断下一步做什么的运行循环也交给了 AWS 和 Anthropic。"
         "团队试用时可以模拟一次任务卡住的情况，看看自己能查到哪一步，又能从哪一步重新开始。"),
    ),
    Comparison(
        "https://vercel.com/changelog/audited-zdr-is-now-live-on-ai-gateway",
        "https://vercel.com/changelog/byok-teams-on-ai-gateway-can-now-use-their-own-keys-for-fallback",
        ("Audited ZDR", "independent"), ("fallback", "Vercel keys"),
        ("Where does a request go if the first provider fails?",
         "Vercel previously let teams disable fallback to Vercel’s keys, keeping requests under their own provider accounts. "
         "Audited ZDR adds a way to select providers whose zero data retention practices have been independently audited. "
         "Trace a failed request through its retry route and check both the account used and the receiving provider’s retention policy."),
        ("第一次请求失败后，重试的数据去了哪里？",
         "Vercel 先前允许团队关闭切换到平台密钥的选项，让请求始终走自有账户。这次 Audited ZDR 又让团队可以选择零数据留存做法经过独立审计的服务商。"
         "检查一次失败后的重试路径，就能分清两件事。请求用了谁的账户？最终收到数据的服务商如何处理留存？"),
    ),
    Comparison(
        "https://www.cerebras.ai/blog/inkling-2",
        "https://thinkingmachines.ai/news/inkling-2-small/",
        ("Inkling 2 Small", "2,000 tokens"), ("Inkling 2 Small", "Tinker"),
        ("What does the Inkling 2 Small speed figure measure?",
         "Thinking Machines initially offered Inkling 2 Small on Tinker and outlined plans for its weights. "
         "Cerebras later reported up to 2,000 tokens per second on its own cloud. "
         "That number describes a particular hosting setup. For an interactive app, also time the wait before the first word appears on the hardware you plan to use."),
        ("Inkling 2 Small 每秒两千个词元，在哪里测的？",
         "Thinking Machines 最初通过 Tinker 提供 Inkling 2 Small，并公布了开放权重的计划。之后 Cerebras 报告的每秒最高 2,000 个词元，测的是自家云平台。"
         "换一套硬件就需要重新测。做交互应用时，还要量一量用户发出请求后多久才能看到第一个字。"),
    ),
    Comparison(
        "https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6",
        "https://www.anthropic.com/news/expanding-safeguards-ai-research",
        ("Opus 5.6", "Sonnet 5.6", "stricter safeguards", "pricing per token"),
        ("next Opus", "pretraining"),
        ("What does unchanged token pricing leave out?",
         "Anthropic says the price per token stayed the same for Opus 5.6 and Sonnet 5.6. "
         "Its earlier research policy singled out the next Opus for restrictions on pretraining work. "
         "For a team comparing upgrades, count completed tasks and time spent on manual review alongside the bill. "
         "The earlier policy alone cannot tell you how often either model will decline your team's requests."),
        ("每个词元价格没变，完成一项工作的成本呢？",
         "Anthropic 称 Opus 5.6 和 Sonnet 5.6 沿用此前的词元单价。更早的政策说明专门提到对下一代 Opus 参与预训练研究的限制。"
         "团队评估升级时，可以在同一批日常任务上同时记下账单、完成量和人工复核时间。仅凭此前的政策，无法推算两个模型在这些任务上的拒答率。"),
        DECEMBER_UPDATE,
    ),
    Comparison(
        "https://openai.com/index/chatgpt-financial-services-updates",
        "https://openai.com/index/introducing-gpt-6-3-astra",
        ("GPT-6.3 Astra", "LSEG", "Grata", "screeners"), ("persistent mode", "hours"),
        ("Did the model improve, or did it get better data?",
         "OpenAI introduced Astra with a mode for long-running work. Its financial services update also names "
         "new data sources including LSEG and Grata. A company screener could now find more matches simply because "
         "it covers more companies. To isolate the model's contribution, compare results on the same dated dataset "
         "and check which companies met every condition."),
        ("筛出的公司更多，是模型进步还是数据更全？",
         "OpenAI 发布 Astra 时强调长时间执行任务的能力。这次金融服务更新还提到了 LSEG 和 Grata 等数据源。"
         "筛选器多找出几家公司，可能只是因为数据库覆盖面扩大了。要看模型本身的贡献，可以固定同一天的数据和筛选条件，逐家核对入选公司是否满足所有要求。"),
        DECEMBER_UPDATE,
    ),
    Comparison(
        "https://deepmind.google/blog/bringing-real-time-security-oversight-to-ai-agents/",
        "https://openai.com/index/human-oversight-of-ai-research",
        ("oversight agent", "multi-step", "actions"), ("research design", "comprehension"),
        ("Can the reviewer explain a permitted action?",
         "DeepMind describes checking actions as an agent works. OpenAI found that researchers sometimes struggled "
         "to explain their agents' research decisions. A team can test both kinds of oversight on one finished assignment. "
         "First check whether each step was allowed. Then ask a colleague to reconstruct why the agent chose that approach."),
        ("每一步都获准执行，复核人能解释为什么吗？",
         "DeepMind 介绍了如何在智能体工作时检查其操作。OpenAI 的调查发现，研究人员有时说不清智能体替他们做出的研究决策。"
         "团队可以用同一项已完成的任务检验两件事。先看每一步是否经过授权，再请另一位同事根据记录还原智能体选择这条路线的理由。"),
        DECEMBER_UPDATE,
    ),
)
_BY_URL = {item.current: item for item in COMPARISONS}


def comparison_modified(record, records, previous):
    note = _BY_URL.get(record.get("url"))
    if note and previous < note.edited_at and article_comparison(record, records, "en"):
        return note.edited_at
    return previous


def _supports(record, terms):
    if (record.get("domain") != "ai" or record.get("legacy_only")
            or (record.get("source") or "").strip().casefold() in {"", "github trending"}
            or record.get("date_basis") != "source_published"
            or (record.get("evidence") or {}).get("type") != "official_release"):
        return False
    for field in ("source_published", "site_published", "published"):
        value = record.get(field)
        if not isinstance(value, datetime) or value.tzinfo is None:
            return False
    if record["source_published"] > record["site_published"]:
        return False
    text = record.get("en") or {}
    summary = " ".join((text.get(key) or "") for key in ("summary", "full")).casefold()
    return all(term.casefold() in summary for term in terms)


def article_comparison(record, records, locale):
    note = _BY_URL.get(record.get("url"))
    if not note or not _supports(record, note.current_terms):
        return None
    for previous in records:
        if (previous.get("url") == note.previous and previous.get("id")
                and previous["id"] != record.get("id")
                and _supports(previous, note.previous_terms)
                and previous["source_published"] < record["source_published"]
                and previous["site_published"] <= record["site_published"]):
            heading, analysis = note.en if locale == "en" else note.zh
            return heading, analysis, previous
    return None
