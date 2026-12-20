"""Bilingual background notes tied to specific source pairs in the AI archive.

Both reports must still qualify for the topic before a note is shown. These are
reading guides to the named releases, never rankings of the latest versions.
"""

from datetime import datetime
from typing import NamedTuple


# Bump for editorial changes to these pages, never on scheduled re-exports.
EDITED_AT = datetime.fromisoformat("2026-12-20T18:07:00+08:00")


class Comparison(NamedTuple):
    sources: tuple[str, str]
    en: tuple[str, str]
    zh: tuple[str, str]


NOTES = {
    "openai": Comparison(
        ("https://openai.com/index/introducing-gpt-6-3-astra",
         "https://vercel.com/changelog/gpt-6-3-astra-now-available-on-ai-gateway"),
        ("What does GPT-6.3 Astra availability mean for a developer?",
         "OpenAI describes a persistent mode for work lasting hours. Vercel confirms access to Astra through its AI Gateway. "
         "Before trusting it with a long coding job, test what happens when the connection times out. "
         "Which service keeps the job running, and can it restore the last completed step?"),
        ("能调用 GPT-6.3 Astra，就能让它连续工作几小时吗？",
         "OpenAI 介绍了可运行数小时的持久模式。Vercel 则宣布旗下 AI Gateway 已接入 Astra。"
         "要把长时间编程任务交给模型，可以先模拟连接超时，看看由谁维持任务运行，重新连接后能否回到上一步。"),
    ),
    "anthropic": Comparison(
        ("https://www.anthropic.com/research/economic-index-data-release-december-2026",
         "https://www.anthropic.com/research/economic-index-december-2026-report"),
        ("Can Claude usage explain a rise in productivity?",
         "Anthropic’s usage data tracks the tasks people bring to Claude. Its economic report measures productivity across industries. "
         "A sector can become more productive while its employees use Claude more often for unrelated reasons. "
         "A stronger test would compare similar workplaces before and after adoption, including time spent checking the work."),
        ("更多人用 Claude，能解释生产率上升吗？",
         "Anthropic 的使用数据记录人们把哪些任务交给 Claude，经济报告则观察各行业的生产率。"
         "两项指标可以同时增长，背后的原因却各不相同。要判断 Claude 贡献了多少，得比较相似企业在引入前后的变化，把人工复核的时间也算进去。"),
    ),
    "gemini": Comparison(
        ("https://deepmind.google/blog/accurate-robust-transcription-for-real-world-audio/",
         "https://deepmind.google/blog/introducing-gemini-live-duplex-1-and-gemini-live-1/"),
        ("Gemini Transcribe Live or Live Duplex for a phone call?",
         "Google describes Transcribe Live 1 as a speech-to-text model and Live Duplex 1 as able to listen while speaking. "
         "For a transcript, check how often the system gets names and numbers wrong. For a voice assistant, try correcting an address while it reads it back. "
         "A perfect transcript can still arrive too late to interrupt the reply."),
        ("电话场景该看 Gemini Transcribe Live 还是 Live Duplex？",
         "按谷歌的介绍，Transcribe Live 1 把语音转成文字，Live Duplex 1 可以边说边听。"
         "做通话记录，值得核对的是姓名和数字的错误率。做语音客服，可以在它复述地址时插话纠正。即使转写完全准确，文字来得太晚也可能错过打断回复的时机。"),
    ),
    "deepseek": Comparison(
        ("https://www.amd.com/en/blogs/2026/run-deepseek-v4-1-flash-ryzen-ai-max-pro-400-agentic-pcs.html",
         "https://vercel.com/changelog/deepseek-v4-1-flash-1214-is-now-available-in-token-pass"),
        ("DeepSeek V4.1 Flash on a PC or through a hosted service?",
         "AMD describes running the 1214 release on a Ryzen AI Max PRO 400 PC. Vercel says Token Pass routes existing requests to the new weights. "
         "That changes who manages upgrades. For a repeatable comparison, record the weights and memory used on the PC and check whether the hosted route lets you pin the same version."),
        ("DeepSeek V4.1 Flash 在本机和云端运行有什么区别？",
         "AMD 介绍了如何在锐龙 AI Max PRO 400 电脑上运行 1214 版，Vercel 则表示 Token Pass 会把已有请求自动转到新权重。"
         "差别之一是谁决定何时升级。想复现同一次测试，先记下本机的权重版本和内存占用，再确认云端能否固定使用同一版本。"),
    ),
    "qwen": Comparison(
        ("https://huggingface.co/blog/qwen4",
         "https://github.com/ollama/ollama/releases/tag/v0.40.21"),
        ("Which Qwen4 features carry over to Ollama?",
         "The Qwen4-35B-A3B announcement lists text, image and video inputs. Ollama’s 0.40.21 release adds support for that model. "
         "Before moving a video workflow, try the same clip and prompt on each setup. Confirm that the application passes frames to the model and measure peak memory while it runs."),
        ("用 Ollama 运行千问，视频输入也能用吗？",
         "Qwen4-35B-A3B 的介绍列出了文本、图片和视频输入，Ollama 0.40.21 的更新记录宣布支持这款模型。"
         "迁移视频任务前，可以在两套环境中使用同一段视频和同一个问题，核对应用是否真的把画面传给模型，同时记录内存峰值。"),
    ),
    "mistral": Comparison(
        ("https://mistral.ai/news/voxtral-transcribe-3-tech-deep-dive",
         "https://mistral.ai/news/mistral-multimodal-embed"),
        ("How could Voxtral and Clipstral help search a meeting?",
         "Mistral describes Voxtral Transcribe 3 as a tool for transcribing speech and identifying speakers. Clipstral puts text and images in a shared search space. "
         "Finding the moment a decision was made could involve both. Search the transcript for who agreed, then check which slide was visible at that time."),
        ("怎样用 Voxtral 和 Clipstral 查找会议中的一次决定？",
         "据 Mistral 介绍，Voxtral Transcribe 3 能转写语音并区分发言者，Clipstral 能让文字与图像一起被检索。"
         "要还原一次会议决定，可以先在转写记录中找出谁在何时表态，再用那句话检索当时展示的幻灯片，核对讨论的是哪一版方案。"),
    ),
    "nvidia": Comparison(
        ("https://blogs.nvidia.com/blog/rtx-spark-desktop-local-ai-available-now/",
         "https://blogs.nvidia.com/blog/dgx-spark-hpc-developer-kit-sc26/"),
        ("RTX Spark or DGX Spark for a desktop AI project?",
         "NVIDIA describes RTX Spark as a compact desktop for local applications and its DGX Spark HPC Developer Kit as a four-node cluster. "
         "For a single assistant, check how much memory its longest conversation uses. For a distributed job, measure how much time the nodes spend exchanging data as you add machines."),
        ("桌面 AI 项目该怎样比较 RTX Spark 和 DGX Spark？",
         "按英伟达的介绍，RTX Spark 是运行本地应用的小型主机，DGX Spark 高性能计算开发套件由四个节点组成。"
         "运行单个助手时，先看最长一次对话占用多少内存。运行分布式任务时，则要测量增加机器后，节点之间交换数据花了多少时间。"),
    ),
}
