"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 43).

Nums 3840-3859 (20 examples).
Focus: document creation, academic workflows, research tasks.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt

EXAMPLES: List[Dict] = [

    # 3840: create meeting notes doc
    _tc(3840, "Create a Word doc for today's meeting notes",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- document creation is a standard tool operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: document_create with create_docx action and template sections. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with python-docx library. (Risk: Medium, library may not be installed)\n"
        "Selection: Option A --- document_create tool handles docx natively with title and content.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates a .docx file with attendees, agenda, discussion, and action items sections.\n\n"
        "ACTION: document_create\n"
        "ACTION_INPUT: {\"action\": \"create_docx\", \"path\": \"Meeting_Notes_20250307.docx\", \"title\": \"Meeting Notes — March 7, 2025\", \"content\": \"## Attendees\\n(fill in)\\n\\n## Agenda\\n1. \\n2. \\n3. \\n\\n## Discussion\\n\\n\\n## Action Items\\n- [ ] \\n- [ ] \\n\\n## Next Meeting\\nDate: TBD\"}"),

    # 3841: create expense report
    _tc(3841, "Make an expense report spreadsheet for this month",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- spreadsheet creation is a standard tool operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: document_create with create_xlsx and CSV-formatted content. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with openpyxl. (Risk: Medium, dependency may be missing)\n"
        "Selection: Option A --- document_create handles xlsx natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates an Excel file with Date, Category, Description, Amount, Receipt columns.\n\n"
        "ACTION: document_create\n"
        "ACTION_INPUT: {\"action\": \"create_xlsx\", \"path\": \"Expense_Report_March_2025.xlsx\", \"title\": \"Expense Report — March 2025\", \"content\": \"Date,Category,Description,Amount,Receipt\\n2025-03-01,Software,GitHub Pro subscription,4.00,Yes\\n2025-03-03,Hardware,USB-C cable,15.99,Yes\\n2025-03-05,Cloud,Lambda Labs GPU (2hr),8.00,Yes\\n2025-03-07,Software,JetBrains license,24.90,Yes\"}"),

    # 3842: search for recent papers on a topic
    _tc(3842, "Find papers about knowledge distillation for small language models",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- academic papers are published constantly\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: academic_search on arxiv for knowledge distillation small LMs. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for recent papers. (Risk: Low, less structured results)\n"
        "Selection: Option A --- academic_search provides structured paper metadata from arxiv.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5+ papers with titles, authors, and key contributions.\n\n"
        "ACTION: academic_search\n"
        "ACTION_INPUT: {\"query\": \"knowledge distillation small language models 2024 2025\", \"source\": \"arxiv\"}"),

    # 3843: search for a specific paper
    _tc(3843, "Find the original LoRA paper",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- paper metadata should be verified from source\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: academic_search on arxiv for LoRA by Hu et al. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for the paper. (Risk: Low, may return blog posts instead)\n"
        "Selection: Option A --- academic_search targets arxiv directly for authoritative paper metadata.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns the 2021 LoRA paper by Hu et al. with arxiv ID 2106.09685.\n\n"
        "ACTION: academic_search\n"
        "ACTION_INPUT: {\"query\": \"LoRA Low-Rank Adaptation Large Language Models Hu\", \"source\": \"arxiv\"}"),

    # 3844: create a presentation outline
    _tc(3844, "Create a PDF with an outline for my AI presentation",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- PDF creation is a standard tool operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: document_create with create_pdf and structured outline. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with reportlab. (Risk: Medium, heavier dependency)\n"
        "Selection: Option A --- document_create handles PDF natively with title and content.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates a 1-page PDF with 5 presentation sections and timing.\n\n"
        "ACTION: document_create\n"
        "ACTION_INPUT: {\"action\": \"create_pdf\", \"path\": \"AI_Presentation_Outline.pdf\", \"title\": \"Local AI Assistants: The Future of Personal Computing\", \"content\": \"Outline:\\n\\n1. Introduction (2 min)\\n   - The shift from cloud to local AI\\n   - Why privacy matters\\n\\n2. Architecture (5 min)\\n   - Qwen2.5-14B on consumer GPU\\n   - ReAct agent framework\\n   - 32 integrated tools\\n\\n3. Demo (8 min)\\n   - Natural language → tool execution\\n   - Multi-step task planning\\n   - Error recovery\\n\\n4. Fine-Tuning Pipeline (5 min)\\n   - SFT + DPO on 5K examples\\n   - Cloud training → local GGUF\\n\\n5. Results & Future (5 min)\\n   - Accuracy benchmarks\\n   - Roadmap: UI automation, VLM\\n\\nTotal: 25 minutes + Q&A\"}"),

    # 3845: search for a library comparison
    _tc(3845, "Compare SQLAlchemy vs Tortoise ORM for async Python",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- library ecosystem evolves rapidly\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current comparison. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may be outdated)\n"
        "Selection: Option A --- web search confirms current state of both libraries.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns feature comparison covering async support, API style, migrations, performance.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"SQLAlchemy vs Tortoise ORM async Python comparison 2025\"}"),

    # 3846: quick calculation with context
    _tc(3846, "If I train for 3 epochs with 5000 examples and batch size 4 with 8 gradient accumulation steps, how many optimization steps is that?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- arithmetic formula is deterministic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with (5000 / (4 * 8)) * 3. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute for the same math. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- calculator is the right tool for a single arithmetic expression.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 468.75 (rounds to ~469 optimization steps).\n\n"
        "ACTION: calculator\n"
        "ACTION_INPUT: {\"expression\": \"(5000 / (4 * 8)) * 3\"}"),

    # 3847: create a project timeline spreadsheet
    _tc(3847, "Create a spreadsheet with the training pipeline timeline",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- spreadsheet creation is a standard tool operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: document_create with create_xlsx and pipeline phases. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with openpyxl for formatted cells. (Risk: Medium, heavier)\n"
        "Selection: Option A --- document_create handles xlsx with CSV-formatted content.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates an Excel file with Phase, Task, Duration, Status, Notes columns.\n\n"
        "ACTION: document_create\n"
        "ACTION_INPUT: {\"action\": \"create_xlsx\", \"path\": \"Training_Timeline.xlsx\", \"title\": \"Sovereign Titan Training Pipeline\", \"content\": \"Phase,Task,Duration,Status,Notes\\nData,Write 5000 SFT examples,2 weeks,In Progress,1041/1500 tool calling done\\nData,Write 3000 DPO pairs,1 week,Pending,After SFT data\\nTraining,SFT on Lambda Labs A100,6 hours,Pending,3 epochs\\nTraining,Merge SFT LoRA,30 min,Pending,peft merge\\nTraining,DPO on merged model,4 hours,Pending,1 epoch\\nExport,Convert to GGUF Q8_0,1 hour,Pending,llama.cpp convert\\nTest,Benchmark on test set,2 hours,Pending,Compare to base model\"}"),

    # 3848: fetch documentation page
    _tc(3848, "What does the Hugging Face PEFT docs say about LoRA config?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- documentation content changes between versions\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the PEFT LoRA docs page directly. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for PEFT LoRA config. (Risk: Low, may return third-party guides)\n"
        "Selection: Option A --- fetching the official docs URL gets authoritative content.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns LoRA parameter descriptions: r, lora_alpha, lora_dropout, target_modules, etc.\n\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://huggingface.co/docs/peft/conceptual_guides/lora\", \"extract_text\": true}"),

    # 3849: research a technical concept
    _mt(3849, "Explain how DPO training works and find the best practices",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- DPO best practices evolve as new research emerges\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current DPO best practices, then academic_search for the paper. (Risk: Low, Time: Medium)\n"
        "Option B: Answer from parametric knowledge only. (Risk: Medium, may miss recent findings)\n"
        "Selection: Option A --- two-step search gives current best practices plus foundational theory.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns recommended beta, learning rate, epochs, and data size for DPO.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"DPO Direct Preference Optimization training best practices hyperparameters 2025\"}\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: DPO Best Practices:\n- Beta (\\u03b2): 0.1 is the standard, 0.05 for stronger preference, 0.2 for weaker\n- Learning rate: 1e-6 to 5e-6 (much lower than SFT)\n- Epochs: Exactly 1 (multiple epochs cause reward hacking)\n- Data: 2,500-5,000 preference pairs is the sweet spot for 14B models\n- Hard negatives: Rejected must be plausible, not garbage\n- Length: Chosen should be 20-30% shorter than rejected\n- Always start from an SFT checkpoint, never raw base model<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- best practices retrieved, now need the foundational paper\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: academic_search for Rafailov et al. DPO paper. (Risk: Low, Time: Fast)\n"
        "Option B: Skip paper lookup and summarize. (Risk: Low, but loses citation)\n"
        "Selection: Option A --- the original paper provides the theoretical foundation.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns DPO paper metadata with arxiv ID 2305.18290.\n\n"
        "ACTION: academic_search\n"
        "ACTION_INPUT: {\"query\": \"Direct Preference Optimization DPO Rafailov 2023\", \"source\": \"arxiv\"}\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: Direct Preference Optimization: Your Language Model is Secretly a Reward Model\nAuthors: Rafailov, Sharma, Mitchell, Ermon, Manning, Finn\nArXiv: 2305.18290 (2023)\nKey insight: DPO eliminates the need for a separate reward model by directly optimizing the policy using preference pairs. The implicit reward is r(x,y) = \\u03b2 log(\\u03c0(y|x)/\\u03c0_ref(y|x)).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "ANSWER: **DPO (Direct Preference Optimization):**\n\nInstead of training a reward model like RLHF, DPO directly optimizes the policy using preference pairs (chosen/rejected). The loss pushes the model to increase probability of chosen responses and decrease probability of rejected ones.\n\n**Best practices for our training:**\n\n| Setting | Value | Why |\n|---------|-------|-----|\n| \\u03b2 (beta) | 0.1 | Standard divergence penalty |\n| Learning rate | 5e-6 | Low for stability |\n| Epochs | **Exactly 1** | Multiple epochs = reward hacking |\n| Data size | 2,500-3,500 pairs | Sweet spot for 14B |\n| Chosen length | 20-30% shorter | Teaches brevity |\n| Starting point | SFT checkpoint | Never raw base model |\n\nPaper: Rafailov et al. (2023) --- [arXiv:2305.18290](https://arxiv.org/abs/2305.18290)\n"
        "<|im_end|>"),

    # 3850: open calculator app
    _tc(3850, "Open the calculator",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Calculator is a standard Windows app\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control with launch action. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Start-Process calc. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is the dedicated tool for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Launches Calculator and returns PID.\n\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Calculator\"}"),

    # 3851: open settings
    _tc(3851, "Open Windows Settings",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Settings is a standard Windows app\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control with launch action. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Start-Process ms-settings:. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control handles app resolution and launch.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Launches Settings and returns PID.\n\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Settings\"}"),

    # 3852: open task manager
    _tc(3852, "Open Task Manager",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Task Manager is a standard Windows utility\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control with launch action. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Start-Process taskmgr. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is the dedicated app launcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Launches taskmgr.exe and returns PID.\n\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Task Manager\"}"),

    # 3853: quick unit conversion
    _tc(3853, "How many terabytes is 20480 megabytes?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- unit conversion is deterministic math\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with 20480 / 1024 / 1024. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute for the same math. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- calculator handles simple arithmetic directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 0.01953125 (approximately 0.02 TB = 20 GB).\n\n"
        "ACTION: calculator\n"
        "ACTION_INPUT: {\"expression\": \"20480 / 1024 / 1024\"}"),

    # 3854: check pip install location
    _tc(3854, "Where is the torch package installed?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed package location is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with python -c to import torch and print path and version. (Risk: Low, Time: Fast)\n"
        "Option B: shell with pip show torch. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- direct import also confirms ROCm/CUDA backend status.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns torch file path, version, CUDA availability, and HIP version.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -c \\\"import torch; print(torch.__file__); print(f'Version: {torch.__version__}'); print(f'CUDA: {torch.cuda.is_available()}'); print(f'ROCm/HIP: {torch.version.hip}')\\\"\"}" ),

    # 3855: quick grep for a function
    _tc(3855, "Find where _try_fast_launch is defined",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- codebase contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with grep -rn for the function definition. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with ast walker. (Risk: Medium, slower for a simple search)\n"
        "Selection: Option A --- grep is the fastest way to find a definition pattern.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns file path and line number for def _try_fast_launch.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"grep -rn 'def _try_fast_launch' sovereign_titan/\"}"),

    # 3856: check file encoding
    _tc(3856, "What encoding is the data file using?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file encoding is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with chardet to detect encoding. (Risk: Low, Time: Fast)\n"
        "Option B: shell with byte-level inspection. (Risk: Low, less robust detection)\n"
        "Selection: Option A --- chardet is the standard library for encoding detection.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns detected encoding name and confidence percentage.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import chardet\\nwith open('data.csv', 'rb') as f:\\n    raw = f.read(10000)\\nresult = chardet.detect(raw)\\nf'Encoding: {result[\\\"encoding\\\"]} (confidence: {result[\\\"confidence\\\"]*100:.0f}%)'\"}"),

    # 3857: look up a keyboard shortcut
    _tc(3857, "What's the VS Code shortcut to go to a file?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- VS Code shortcuts are well-documented stable knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for VS Code shortcuts. (Risk: Low, unnecessary for stable knowledge)\n"
        "Selection: Option A --- VS Code keyboard shortcuts are stable, well-known references.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **Ctrl+P** --- opens the Quick Open file picker in VS Code.\n\nOther useful shortcuts:\n| Shortcut | Action |\n|----------|--------|\n| Ctrl+P | Go to file |\n| Ctrl+Shift+P | Command palette |\n| Ctrl+G | Go to line |\n| Ctrl+Shift+F | Search across files |\n| Ctrl+` | Toggle terminal |"),

    # 3858: hex color conversion
    _tc(3858, "Convert the hex color #4CAF50 to RGB",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- hex conversion is deterministic but verifying via code is cleaner\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute to parse hex and convert to RGB tuple. (Risk: Low, Time: Fast)\n"
        "Option B: calculator with manual hex math. (Risk: Medium, error-prone)\n"
        "Selection: Option A --- Python hex parsing is precise and also provides CSS format.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns RGB(76, 175, 80) --- Material Design Green.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"hex_color = '#4CAF50'\\nr = int(hex_color[1:3], 16)\\ng = int(hex_color[3:5], 16)\\nb = int(hex_color[5:7], 16)\\nhsl_h = 122  # approximate\\nf'Hex: {hex_color}\\\\nRGB: ({r}, {g}, {b})\\\\nCSS: rgb({r}, {g}, {b})\\\\nName: Material Design Green'\"}"),

    # 3859: multi-step: research and create summary doc
    _mt(3859, "Research GGUF format and save a summary",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- GGUF spec evolves with llama.cpp releases\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for GGUF format, then file_write a summary. (Risk: Low, Time: Medium)\n"
        "Option B: Answer from parametric knowledge only. (Risk: Medium, may miss recent changes)\n"
        "Selection: Option A --- web search gets the latest specification details.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns GGUF specification covering format structure, quantization levels, and tools.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"GGUF format specification llama.cpp model quantization\"}\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: GGUF (GPT-Generated Unified Format):\n- Successor to GGML format, created by llama.cpp\n- Single-file format containing model weights + metadata + tokenizer\n- Supports multiple quantization levels: Q2_K through Q8_0, F16, F32\n- Key advantages: portable, self-contained, mmap-compatible for fast loading\n- Metadata: model architecture, vocab size, context length, tokenizer config\n- Used by llama.cpp, ollama, LM Studio, kobold.cpp<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- GGUF overview retrieved, now saving to file\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write a formatted markdown summary. (Risk: Low, Time: Fast)\n"
        "Option B: document_create as PDF. (Risk: Low, markdown is simpler to edit later)\n"
        "Selection: Option A --- markdown file is easy to edit and version-control.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Writes gguf_format_notes.md with format overview, quantization table, and tools.\n\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \"gguf_format_notes.md\", \"content\": \"# GGUF Format Summary\\n\\n**GGUF** (GPT-Generated Unified Format) --- the standard model distribution format for llama.cpp and derivatives.\\n\\n## Key Features\\n- Single file contains: weights + metadata + tokenizer\\n- Memory-mapped loading (fast startup)\\n- Portable across platforms\\n\\n## Quantization Levels\\n| Type | Bits | Quality | VRAM (14B) |\\n|------|------|---------|------------|\\n| F16 | 16 | Best | ~28 GB |\\n| Q8_0 | 8 | Excellent | ~14 GB |\\n| Q5_K_M | 5.5 | Very Good | ~10 GB |\\n| Q4_K_M | 4.5 | Good | ~8 GB |\\n| Q2_K | 2.5 | Usable | ~5 GB |\\n\\n## Tools\\n- `convert_hf_to_gguf.py` --- HuggingFace -> GGUF\\n- `quantize` --- GGUF F16 -> quantized GGUF\\n- `llama-cli` --- test inference\\n\\n## Used By\\nllama.cpp, ollama, LM Studio, kobold.cpp, text-generation-webui\\n\"}\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: File written: gguf_format_notes.md (678 bytes)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "ANSWER: Research saved to `gguf_format_notes.md`. Key takeaways:\n\n- GGUF is the standard single-file format (weights + metadata + tokenizer)\n- For our 14B model on 20GB VRAM: **Q8_0** (~14 GB) or **Q5_K_M** (~10 GB)\n- Convert with `convert_hf_to_gguf.py` from llama.cpp\n"
        "<|im_end|>"),
]
