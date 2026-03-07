"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 43).

Nums 3840-3859 (20 examples).
Focus: document creation, academic workflows, research tasks.
"""

from typing import Dict, List

from r5_tool_calling_01 import _SYS


def _tc(num: int, user: str, trace: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}


def _mt(num: int, user: str, turns: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"{turns}"
    )}


EXAMPLES: List[Dict] = [

    # 3840: create meeting notes doc
    _tc(3840, "Create a Word doc for today's meeting notes",
        "THOUGHT: G:create meeting notes document | H:none | N:Word doc | T:document_create\n"
        "ACTION: document_create\n"
        "ACTION_INPUT: {\"action\": \"create_docx\", \"path\": \"Meeting_Notes_20250307.docx\", \"title\": \"Meeting Notes — March 7, 2025\", \"content\": \"## Attendees\\n(fill in)\\n\\n## Agenda\\n1. \\n2. \\n3. \\n\\n## Discussion\\n\\n\\n## Action Items\\n- [ ] \\n- [ ] \\n\\n## Next Meeting\\nDate: TBD\"}\n"
        "OBSERVATION: Created: Meeting_Notes_20250307.docx (1 page, 1.2 KB)\n"
        "ANSWER: Created `Meeting_Notes_20250307.docx` with sections for attendees, agenda, discussion, action items, and next meeting. Ready to fill in."),

    # 3841: create expense report
    _tc(3841, "Make an expense report spreadsheet for this month",
        "THOUGHT: G:create expense report | H:none | N:Excel spreadsheet | T:document_create\n"
        "ACTION: document_create\n"
        "ACTION_INPUT: {\"action\": \"create_xlsx\", \"path\": \"Expense_Report_March_2025.xlsx\", \"title\": \"Expense Report — March 2025\", \"content\": \"Date,Category,Description,Amount,Receipt\\n2025-03-01,Software,GitHub Pro subscription,4.00,Yes\\n2025-03-03,Hardware,USB-C cable,15.99,Yes\\n2025-03-05,Cloud,Lambda Labs GPU (2hr),8.00,Yes\\n2025-03-07,Software,JetBrains license,24.90,Yes\"}\n"
        "OBSERVATION: Created: Expense_Report_March_2025.xlsx (1 sheet, 5 rows, 5 columns)\n"
        "ANSWER: Created `Expense_Report_March_2025.xlsx` with 4 expenses totaling **$52.89**. Add more rows as needed."),

    # 3842: search for recent papers on a topic
    _tc(3842, "Find papers about knowledge distillation for small language models",
        "THOUGHT: G:knowledge distillation small LMs | H:none | N:academic search | T:academic_search\n"
        "ACTION: academic_search\n"
        "ACTION_INPUT: {\"query\": \"knowledge distillation small language models 2024 2025\", \"source\": \"arxiv\"}\n"
        "OBSERVATION: Results:\n1. \"Distilling Step-by-Step\" - Hsieh et al. (2023) - distill reasoning, not just outputs\n2. \"MiniLLM: Knowledge Distillation of Large Language Models\" - Gu et al. (2024)\n3. \"TinyAgent: Function Calling at the Edge\" - Erdogan et al. (2024) - 1.1B agent model\n4. \"Orca 2: Teaching Small LMs How to Reason\" - Mitra et al. (2023) - Microsoft\n5. \"Lion: Adversarial Distillation of Proprietary LLMs\" - Jiang et al. (2024)\n"
        "ANSWER: Key papers on knowledge distillation for small LMs:\n\n| Paper | Key Idea |\n|-------|---------|\n| **Distilling Step-by-Step** | Distill CoT reasoning, not just final answers |\n| **MiniLLM** | Reverse KL divergence for better distillation |\n| **TinyAgent** | 1.1B model for function calling at the edge |\n| **Orca 2** | Teach small models *how* to reason, not what to say |\n| **Lion** | Adversarial approach to distill from closed models |\n\nTinyAgent is especially relevant for Sovereign Titan's use case."),

    # 3843: search for a specific paper
    _tc(3843, "Find the original LoRA paper",
        "THOUGHT: G:find LoRA paper | H:none | N:academic search | T:academic_search\n"
        "ACTION: academic_search\n"
        "ACTION_INPUT: {\"query\": \"LoRA Low-Rank Adaptation Large Language Models Hu\", \"source\": \"arxiv\"}\n"
        "OBSERVATION: LoRA: Low-Rank Adaptation of Large Language Models\nAuthors: Edward J. Hu, Yelong Shen, Phillip Wallis, Zeyuan Allen-Zhu, Yuanzhi Li, Shean Wang, Lu Wang, Weizhu Chen\nArXiv: 2106.09685\nYear: 2021 (revised 2022)\nCitations: 8,500+\nAbstract: We propose LoRA which freezes pre-trained model weights and injects trainable low-rank decomposition matrices into each layer. LoRA reduces trainable parameters by 10,000x and GPU memory by 3x compared to fine-tuning.\n"
        "ANSWER: **LoRA: Low-Rank Adaptation of Large Language Models**\n\n- Authors: Hu et al. (Microsoft)\n- ArXiv: [2106.09685](https://arxiv.org/abs/2106.09685)\n- Published: 2021 (revised 2022)\n- Citations: 8,500+\n- Key result: 10,000x fewer trainable params, 3x less GPU memory\n\nThis is the foundational paper for parameter-efficient fine-tuning."),

    # 3844: create a presentation outline
    _tc(3844, "Create a PDF with an outline for my AI presentation",
        "THOUGHT: G:create presentation outline PDF | H:none | N:PDF creation | T:document_create\n"
        "ACTION: document_create\n"
        "ACTION_INPUT: {\"action\": \"create_pdf\", \"path\": \"AI_Presentation_Outline.pdf\", \"title\": \"Local AI Assistants: The Future of Personal Computing\", \"content\": \"Outline:\\n\\n1. Introduction (2 min)\\n   - The shift from cloud to local AI\\n   - Why privacy matters\\n\\n2. Architecture (5 min)\\n   - Qwen2.5-14B on consumer GPU\\n   - ReAct agent framework\\n   - 32 integrated tools\\n\\n3. Demo (8 min)\\n   - Natural language → tool execution\\n   - Multi-step task planning\\n   - Error recovery\\n\\n4. Fine-Tuning Pipeline (5 min)\\n   - SFT + DPO on 5K examples\\n   - Cloud training → local GGUF\\n\\n5. Results & Future (5 min)\\n   - Accuracy benchmarks\\n   - Roadmap: UI automation, VLM\\n\\nTotal: 25 minutes + Q&A\"}\n"
        "OBSERVATION: Created: AI_Presentation_Outline.pdf (1 page, 3.2 KB)\n"
        "ANSWER: Created `AI_Presentation_Outline.pdf` — 25-minute presentation with 5 sections: intro, architecture, demo, fine-tuning, results."),

    # 3845: search for a library comparison
    _tc(3845, "Compare SQLAlchemy vs Tortoise ORM for async Python",
        "THOUGHT: G:SQLAlchemy vs Tortoise ORM | H:none | N:comparison search | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"SQLAlchemy vs Tortoise ORM async Python comparison 2025\"}\n"
        "OBSERVATION: SQLAlchemy vs Tortoise ORM:\n- SQLAlchemy 2.0: Full async support via asyncio extension, mature ecosystem, most popular ORM\n- Tortoise ORM: Django-like syntax, async-first, lighter weight\n- Performance: Similar for most workloads; Tortoise slightly faster for simple queries\n- Ecosystem: SQLAlchemy has far more plugins, tutorials, StackOverflow answers\n- Migrations: SQLAlchemy uses Alembic; Tortoise uses Aerich\n- Learning curve: Tortoise is simpler; SQLAlchemy more powerful but complex\n"
        "ANSWER: **SQLAlchemy 2.0 vs Tortoise ORM:**\n\n| Feature | SQLAlchemy 2.0 | Tortoise ORM |\n|---------|---------------|---------------|\n| Async support | Yes (extension) | Native (async-first) |\n| API style | Expressive, powerful | Django-like, simple |\n| Ecosystem | Massive | Growing |\n| Migrations | Alembic | Aerich |\n| Performance | Excellent | Slightly faster (simple) |\n| Learning curve | Steeper | Easier |\n\n**Choose SQLAlchemy** for complex projects with existing codebase.\n**Choose Tortoise** for new async-first projects that want simplicity."),

    # 3846: quick calculation with context
    _tc(3846, "If I train for 3 epochs with 5000 examples and batch size 4 with 8 gradient accumulation steps, how many optimization steps is that?",
        "THOUGHT: G:calculate optimization steps | H:training params | N:math | T:calculator\n"
        "ACTION: calculator\n"
        "ACTION_INPUT: {\"expression\": \"(5000 / (4 * 8)) * 3\"}\n"
        "OBSERVATION: 468.75\n"
        "ANSWER: **~469 optimization steps** (5000 examples ÷ 32 effective batch size × 3 epochs). With save_steps=100, you'll get ~4 checkpoints plus the final one."),

    # 3847: create a project timeline spreadsheet
    _tc(3847, "Create a spreadsheet with the training pipeline timeline",
        "THOUGHT: G:create training timeline | H:none | N:Excel spreadsheet | T:document_create\n"
        "ACTION: document_create\n"
        "ACTION_INPUT: {\"action\": \"create_xlsx\", \"path\": \"Training_Timeline.xlsx\", \"title\": \"Sovereign Titan Training Pipeline\", \"content\": \"Phase,Task,Duration,Status,Notes\\nData,Write 5000 SFT examples,2 weeks,In Progress,1041/1500 tool calling done\\nData,Write 3000 DPO pairs,1 week,Pending,After SFT data\\nTraining,SFT on Lambda Labs A100,6 hours,Pending,3 epochs\\nTraining,Merge SFT LoRA,30 min,Pending,peft merge\\nTraining,DPO on merged model,4 hours,Pending,1 epoch\\nExport,Convert to GGUF Q8_0,1 hour,Pending,llama.cpp convert\\nTest,Benchmark on test set,2 hours,Pending,Compare to base model\"}\n"
        "OBSERVATION: Created: Training_Timeline.xlsx (1 sheet, 8 rows, 5 columns)\n"
        "ANSWER: Created `Training_Timeline.xlsx` with 7 pipeline phases from data collection through benchmarking."),

    # 3848: fetch documentation page
    _tc(3848, "What does the Hugging Face PEFT docs say about LoRA config?",
        "THOUGHT: G:PEFT LoRA config docs | H:known docs URL | N:fetch page | T:web_fetch\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://huggingface.co/docs/peft/conceptual_guides/lora\", \"extract_text\": true}\n"
        "OBSERVATION: LoRA - PEFT Documentation\n\nLoRA (Low-Rank Adaptation) adds small trainable matrices to existing layers.\n\nKey parameters:\nr - Rank of the low-rank matrices (8-64 typical)\nlora_alpha - Scaling factor (usually 2x r)\nlora_dropout - Dropout for regularization (0.05-0.1)\ntarget_modules - Which layers to adapt (q_proj, v_proj, etc.)\ntask_type - CAUSAL_LM for text generation\nbias - 'none' recommended for most cases\n"
        "ANSWER: **PEFT LoRA Configuration:**\n\n| Parameter | Typical Value | Purpose |\n|-----------|--------------|----------|\n| r | 8-64 | Rank of low-rank matrices |\n| lora_alpha | 2×r | Scaling factor |\n| lora_dropout | 0.05-0.1 | Regularization |\n| target_modules | q_proj, v_proj, etc. | Layers to adapt |\n| task_type | CAUSAL_LM | For text generation |\n| bias | none | Recommended default |"),

    # 3849: research a technical concept
    _mt(3849, "Explain how DPO training works and find the best practices",
        "<|im_start|>assistant\n"
        "THOUGHT: G:DPO training explanation + best practices | H:none | N:search for details | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"DPO Direct Preference Optimization training best practices hyperparameters 2025\"}\n"
        "OBSERVATION: DPO Best Practices:\n- Beta (β): 0.1 is the standard, 0.05 for stronger preference, 0.2 for weaker\n- Learning rate: 1e-6 to 5e-6 (much lower than SFT)\n- Epochs: Exactly 1 (multiple epochs cause reward hacking)\n- Data: 2,500-5,000 preference pairs is the sweet spot for 14B models\n- Hard negatives: Rejected must be plausible, not garbage\n- Length: Chosen should be 20-30% shorter than rejected\n- Always start from an SFT checkpoint, never raw base model\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: got best practices | S:2/2 get the paper for technical details\n"
        "ACTION: academic_search\n"
        "ACTION_INPUT: {\"query\": \"Direct Preference Optimization DPO Rafailov 2023\", \"source\": \"arxiv\"}\n"
        "OBSERVATION: Direct Preference Optimization: Your Language Model is Secretly a Reward Model\nAuthors: Rafailov, Sharma, Mitchell, Ermon, Manning, Finn\nArXiv: 2305.18290 (2023)\nKey insight: DPO eliminates the need for a separate reward model by directly optimizing the policy using preference pairs. The implicit reward is r(x,y) = β log(π(y|x)/π_ref(y|x)).\n"
        "ANSWER: **DPO (Direct Preference Optimization):**\n\nInstead of training a reward model like RLHF, DPO directly optimizes the policy using preference pairs (chosen/rejected). The loss pushes the model to increase probability of chosen responses and decrease probability of rejected ones.\n\n**Best practices for our training:**\n\n| Setting | Value | Why |\n|---------|-------|-----|\n| β (beta) | 0.1 | Standard divergence penalty |\n| Learning rate | 5e-6 | Low for stability |\n| Epochs | **Exactly 1** | Multiple epochs = reward hacking |\n| Data size | 2,500-3,500 pairs | Sweet spot for 14B |\n| Chosen length | 20-30% shorter | Teaches brevity |\n| Starting point | SFT checkpoint | Never raw base model |\n\nPaper: Rafailov et al. (2023) — [arXiv:2305.18290](https://arxiv.org/abs/2305.18290)\n"
        "<|im_end|>"),

    # 3850: open calculator app
    _tc(3850, "Open the calculator",
        "THOUGHT: G:open Calculator | H:none | N:launch app | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Calculator\"}\n"
        "OBSERVATION: Launched Calculator (PID: 30500)\n"
        "ANSWER: Calculator is open."),

    # 3851: open settings
    _tc(3851, "Open Windows Settings",
        "THOUGHT: G:open Settings | H:none | N:launch app | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Settings\"}\n"
        "OBSERVATION: Launched Settings (PID: 30600)\n"
        "ANSWER: Windows Settings opened."),

    # 3852: open task manager
    _tc(3852, "Open Task Manager",
        "THOUGHT: G:open Task Manager | H:none | N:launch system tool | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Task Manager\"}\n"
        "OBSERVATION: Launched taskmgr.exe (PID: 30700)\n"
        "ANSWER: Task Manager is open."),

    # 3853: quick unit conversion
    _tc(3853, "How many terabytes is 20480 megabytes?",
        "THOUGHT: G:MB to TB conversion | H:20480 MB | N:math | T:calculator\n"
        "ACTION: calculator\n"
        "ACTION_INPUT: {\"expression\": \"20480 / 1024 / 1024\"}\n"
        "OBSERVATION: 0.01953125\n"
        "ANSWER: 20,480 MB = **20 GB** = **0.0195 TB**. (That's your GPU VRAM!)"),

    # 3854: check pip install location
    _tc(3854, "Where is the torch package installed?",
        "THOUGHT: G:find torch install location | H:pip | N:package location | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -c \\\"import torch; print(torch.__file__); print(f'Version: {torch.__version__}'); print(f'CUDA: {torch.cuda.is_available()}'); print(f'ROCm/HIP: {torch.version.hip}')\\\"\"}\n"
        "OBSERVATION: C:\\Users\\treyd\\AppData\\Local\\Programs\\Python\\Python310\\Lib\\site-packages\\torch\\__init__.py\nVersion: 2.2.0+rocm5.7\nCUDA: True\nROCm/HIP: 5.7.31921\n"
        "ANSWER: PyTorch installation:\n\n| Field | Value |\n|-------|-------|\n| Location | Python310/site-packages/torch |\n| Version | 2.2.0+rocm5.7 |\n| HIP/ROCm | 5.7.31921 |\n| GPU available | Yes |"),

    # 3855: quick grep for a function
    _tc(3855, "Find where _try_fast_launch is defined",
        "THOUGHT: G:find function definition | H:project | N:grep | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"grep -rn 'def _try_fast_launch' sovereign_titan/\"}\n"
        "OBSERVATION: sovereign_titan/agents/react.py:890:    async def _try_fast_launch(self, user_input: str) -> Optional[str]:\n"
        "ANSWER: `_try_fast_launch` is defined at **`agents/react.py:890`**."),

    # 3856: check file encoding
    _tc(3856, "What encoding is the data file using?",
        "THOUGHT: G:detect file encoding | H:file | N:encoding detection | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import chardet\\nwith open('data.csv', 'rb') as f:\\n    raw = f.read(10000)\\nresult = chardet.detect(raw)\\nf'Encoding: {result[\\\"encoding\\\"]} (confidence: {result[\\\"confidence\\\"]*100:.0f}%)'\"}\n"
        "OBSERVATION: Encoding: utf-8 (confidence: 99%)\n"
        "ANSWER: The file is **UTF-8** encoded (99% confidence)."),

    # 3857: look up a keyboard shortcut
    _tc(3857, "What's the VS Code shortcut to go to a file?",
        "THOUGHT: G:VS Code go to file shortcut | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: **Ctrl+P** — opens the Quick Open file picker in VS Code.\n\nOther useful shortcuts:\n| Shortcut | Action |\n|----------|--------|\n| Ctrl+P | Go to file |\n| Ctrl+Shift+P | Command palette |\n| Ctrl+G | Go to line |\n| Ctrl+Shift+F | Search across files |\n| Ctrl+` | Toggle terminal |"),

    # 3858: hex color conversion
    _tc(3858, "Convert the hex color #4CAF50 to RGB",
        "THOUGHT: G:hex to RGB conversion | H:hex code | N:color conversion | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"hex_color = '#4CAF50'\\nr = int(hex_color[1:3], 16)\\ng = int(hex_color[3:5], 16)\\nb = int(hex_color[5:7], 16)\\nhsl_h = 122  # approximate\\nf'Hex: {hex_color}\\\\nRGB: ({r}, {g}, {b})\\\\nCSS: rgb({r}, {g}, {b})\\\\nName: Material Design Green'\"}\n"
        "OBSERVATION: Hex: #4CAF50\\nRGB: (76, 175, 80)\\nCSS: rgb(76, 175, 80)\\nName: Material Design Green\n"
        "ANSWER: **#4CAF50** → RGB(**76, 175, 80**)\n\nThat's Material Design Green. CSS: `rgb(76, 175, 80)`"),

    # 3859: multi-step: research and create summary doc
    _mt(3859, "Research GGUF format and save a summary",
        "<|im_start|>assistant\n"
        "THOUGHT: G:research GGUF format | H:none | N:web search | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"GGUF format specification llama.cpp model quantization\"}\n"
        "OBSERVATION: GGUF (GPT-Generated Unified Format):\n- Successor to GGML format, created by llama.cpp\n- Single-file format containing model weights + metadata + tokenizer\n- Supports multiple quantization levels: Q2_K through Q8_0, F16, F32\n- Key advantages: portable, self-contained, mmap-compatible for fast loading\n- Metadata: model architecture, vocab size, context length, tokenizer config\n- Used by llama.cpp, ollama, LM Studio, kobold.cpp\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: have GGUF overview | S:2/2 save summary\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \"gguf_format_notes.md\", \"content\": \"# GGUF Format Summary\\n\\n**GGUF** (GPT-Generated Unified Format) — the standard model distribution format for llama.cpp and derivatives.\\n\\n## Key Features\\n- Single file contains: weights + metadata + tokenizer\\n- Memory-mapped loading (fast startup)\\n- Portable across platforms\\n\\n## Quantization Levels\\n| Type | Bits | Quality | VRAM (14B) |\\n|------|------|---------|------------|\\n| F16 | 16 | Best | ~28 GB |\\n| Q8_0 | 8 | Excellent | ~14 GB |\\n| Q5_K_M | 5.5 | Very Good | ~10 GB |\\n| Q4_K_M | 4.5 | Good | ~8 GB |\\n| Q2_K | 2.5 | Usable | ~5 GB |\\n\\n## Tools\\n- `convert_hf_to_gguf.py` — HuggingFace → GGUF\\n- `quantize` — GGUF F16 → quantized GGUF\\n- `llama-cli` — test inference\\n\\n## Used By\\nllama.cpp, ollama, LM Studio, kobold.cpp, text-generation-webui\\n\"}\n"
        "OBSERVATION: File written: gguf_format_notes.md (678 bytes)\n"
        "ANSWER: Research saved to `gguf_format_notes.md`. Key takeaways:\n\n- GGUF is the standard single-file format (weights + metadata + tokenizer)\n- For our 14B model on 20GB VRAM: **Q8_0** (~14 GB) or **Q5_K_M** (~10 GB)\n- Convert with `convert_hf_to_gguf.py` from llama.cpp\n"
        "<|im_end|>"),
]
