# Choosing a free AI provider

Research done 19 Oct 2026 for Modelling rung 3: an AI language model that labels job ads by following the labelling guide. The project's rule is that every resource is free, so the question was which provider can classify about 400 new ads a day, permanently, at no cost, under terms that suit Adzuna's content.

## The requirements

| Requirement | Why |
|---|---|
| **Free every day, permanently** | Project rule: every resource free. Trial credits and time-limited offers do not qualify |
| **Enough volume** | About 400 new keyword ads a day, each about 1,500 tokens in (guide plus ad) and 50 out |
| **Does not train on what we send, and no human review** | The ads are Adzuna's content, which may not be republished; handing them to a provider to train on or read is a poor fit |
| **Allowed for ongoing use** | Not "evaluation only" |
| **Stable** | Pinned models, not a rotating free pool |

## What was checked

Primary sources (the provider's own pages) were used for every deciding fact; secondary sources are marked.

| Provider | Free offer | Deciding fact | Verdict |
|---|---|---|---|
| **Cloudflare Workers AI** | 10,000 neurons a day, reset daily | "Cloudflare does not use Customer Content processed by Workers AI to train AI models." Enough for about 400 to 1,000 ads a day on mid-size models | **Chosen** |
| Google Gemini (free tier) | Unclear: reports from about 20 to 1,500 requests a day after 2026 cuts (secondary) | Free-tier content is used to improve Google products, and "human reviewers may read, annotate, and process your API input and output" | Rejected |
| NVIDIA NIM | 10,000 requests a day per model, very large models (secondary) | Trial terms: "internal testing and evaluation purposes, not in production", "for a limited time", and NVIDIA collects "User Content and Generated Content to improve NVIDIA products and services, including AI models" | Rejected |
| Groq | 1,000 requests a day | 200,000 tokens a day caps it near 130 ads a day (secondary). Not retained by default; training not stated in its data page; secondary sources say its agreement forbids training | Possible backup |
| Mistral | $10 a month of credits (secondary) | Free-mode prompts may be used for training unless you opt out (secondary) | Possible only with opt-out; not verified |
| Hugging Face Inference Providers | None for free accounts | Pricing page: free users get no monthly credits | Rejected |
| DeepSeek API | None | Paid, though cheap: about $3 to $6 a month at our volume | Rejected (not free); next step up if the free rule ever relaxes |
| OpenRouter `:free` models | 50 requests a day, or 1,000 after a one-off $10 purchase (secondary) | Many free providers require allowing logging or training (secondary); free lineup rotates | Rejected |
| GitHub Models | About 50 to 150 requests a day (secondary) | Too few | Rejected |
| OVHcloud AI Endpoints | Anonymous, no sign-up | 2 requests a minute | Rejected |
| Kilo Code, LLM7.io | Free gateways | Rotating pools, unclear data terms | Rejected |
| ModelScope, SiliconFlow | Free tiers | Real-name identity verification required | Rejected |

## "Free API keys" on GitHub

Three different things carry that label:

| Kind | Example | Verdict |
|---|---|---|
| Directories of providers' free tiers, where you create your own key | `mnfst/awesome-free-llm-apis`, 10,652 stars | Legitimate: a map of offers, and the source of several leads above |
| Reverse-engineered access through other websites | `xtekky/gpt4free`, 66,893 stars | Not used: unauthorised use of other services, unstable |
| Shared or leaked keys | Many small repositories | Never: someone else's credentials, unauthorised access |

## Cost of the chosen option

Cloudflare publishes a cost per model in neurons (10,000 free a day). At about 400 ads a day:

| Model | Neurons a day | Within free? |
|---|---|---|
| Qwen3 30B (`@cf/qwen/qwen3-30b-a3b-fp8`) | about 3,400 | Yes |
| Gemma 4 26B (`@cf/google/gemma-4-26b-a4b-it`) | about 6,000 | Yes |
| Llama 3.3 70B | about 20,000 | No |

Both candidates are scored on the 300 training labels (together about 7,000 neurons, one day's allowance); the better one, with its prompt, is frozen before the sealed test. If the daily allowance runs out, ads fall back to the own text model and are marked, so the system never stops and never costs money.

## Sources

- [Workers AI data usage](https://developers.cloudflare.com/workers-ai/platform/data-usage/), [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/)
- [Gemini API terms](https://ai.google.dev/gemini-api/terms)
- [NVIDIA API Trial Terms of Service](https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf), [NVIDIA NIM FAQ](https://forums.developer.nvidia.com/t/nvidia-nim-faq/300317)
- [Groq: your data](https://console.groq.com/docs/your-data), [Groq services agreement](https://console.groq.com/docs/legal/services-agreement), [Groq free tier limits (benchlm.ai)](https://benchlm.ai/md/free-tier/groq.md)
- [Hugging Face Inference Providers pricing](https://huggingface.co/docs/inference-providers/pricing)
- [DeepSeek API pricing](https://api-docs.deepseek.com/quick_start/pricing)
- [OpenRouter free models (benchlm.ai)](https://benchlm.ai/md/free-tier/openrouter.md), [NovelCrafter on OpenRouter free models](https://www.novelcrafter.com/help/faq/ai-connections/open-router-free)
- [mnfst/awesome-free-llm-apis](https://github.com/mnfst/awesome-free-llm-apis), [GPT4Free on PyPI](https://pypi.org/project/gpt4free)
- [Leaked AI keys on GitHub (Cyble)](https://cyble.com/blog/when-ai-secrets-go-public-chatgpt/)
