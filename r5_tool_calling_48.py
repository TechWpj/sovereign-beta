"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 48).

Nums 3940-3959 (20 examples).
Focus: file management, compression, permissions, directory operations.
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

    # 3940: zip a folder
    _tc(3940, "Zip up my Documents/reports folder",
        "THOUGHT: G:compress reports folder | H:Documents/reports | N:archive creation | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Compress-Archive -Path ~/Documents/reports -DestinationPath ~/Documents/reports.zip -Force; (Get-Item ~/Documents/reports.zip).Length / 1MB | ForEach-Object { [math]::Round($_, 1) }\"}\n"
        "OBSERVATION: 24.3\n"
        "ANSWER: Created **reports.zip** (24.3 MB) at `~/Documents/reports.zip`."),

    # 3941: extract a zip
    _tc(3941, "Extract the archive on my desktop called backup.zip",
        "THOUGHT: G:extract backup.zip | H:Desktop/backup.zip | N:unzip | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Expand-Archive -Path ~/Desktop/backup.zip -DestinationPath ~/Desktop/backup -Force; Get-ChildItem ~/Desktop/backup | Measure-Object | Select-Object -ExpandProperty Count\"}\n"
        "OBSERVATION: 15\n"
        "ANSWER: Extracted **backup.zip** to `~/Desktop/backup/` — **15 items** inside."),

    # 3942: rename multiple files
    _tc(3942, "Rename all .txt files in Downloads to have a .md extension",
        "THOUGHT: G:batch rename .txt to .md | H:Downloads folder | N:file rename | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$files = Get-ChildItem ~/Downloads/*.txt; $files | Rename-Item -NewName { $_.Name -replace '\\.txt$','.md' }; \\\"Renamed $($files.Count) files\\\"\"}\n"
        "OBSERVATION: Renamed 8 files\n"
        "ANSWER: Renamed **8 files** from `.txt` to `.md` in your Downloads folder."),

    # 3943: create directory structure
    _tc(3943, "Create a project folder structure for a new Python app called 'analyzer'",
        "THOUGHT: G:create Python project structure | H:name=analyzer | N:directory creation | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$base = '~/Desktop/analyzer'; @('src','tests','docs','data') | ForEach-Object { New-Item -ItemType Directory -Path \\\"$base/$_\\\" -Force | Out-Null }; @('src/__init__.py','src/main.py','tests/__init__.py','tests/test_main.py','README.md','requirements.txt','.gitignore') | ForEach-Object { New-Item -ItemType File -Path \\\"$base/$_\\\" -Force | Out-Null }; Get-ChildItem $base -Recurse | Select-Object FullName\"}\n"
        "OBSERVATION: C:\\Users\\treyd\\Desktop\\analyzer\\src\nC:\\Users\\treyd\\Desktop\\analyzer\\tests\nC:\\Users\\treyd\\Desktop\\analyzer\\docs\nC:\\Users\\treyd\\Desktop\\analyzer\\data\nC:\\Users\\treyd\\Desktop\\analyzer\\src\\__init__.py\nC:\\Users\\treyd\\Desktop\\analyzer\\src\\main.py\nC:\\Users\\treyd\\Desktop\\analyzer\\tests\\__init__.py\nC:\\Users\\treyd\\Desktop\\analyzer\\tests\\test_main.py\nC:\\Users\\treyd\\Desktop\\analyzer\\README.md\nC:\\Users\\treyd\\Desktop\\analyzer\\requirements.txt\nC:\\Users\\treyd\\Desktop\\analyzer\\.gitignore\n"
        "ANSWER: Created **analyzer** project at `~/Desktop/analyzer/`:\n\n```\nanalyzer/\n  src/\n    __init__.py\n    main.py\n  tests/\n    __init__.py\n    test_main.py\n  docs/\n  data/\n  README.md\n  requirements.txt\n  .gitignore\n```"),

    # 3944: check file permissions
    _tc(3944, "Who has access to config.json in the sovereign folder?",
        "THOUGHT: G:file permissions for config.json | H:sovereign folder | N:ACL query | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Acl ~/Desktop/sovereign/config.json | Select-Object -ExpandProperty Access | Select-Object IdentityReference,FileSystemRights,AccessControlType | Format-Table -AutoSize\"}\n"
        "OBSERVATION: IdentityReference          FileSystemRights AccessControlType\n-----------------          ---------------- -----------------\nBUILTIN\\Administrators     FullControl      Allow\nNT AUTHORITY\\SYSTEM        FullControl      Allow\nDESKTOP-ABC\\treyd          FullControl      Allow\n"
        "ANSWER: **config.json** permissions:\n\n| User | Rights | Type |\n|------|--------|------|\n| treyd | Full Control | Allow |\n| Administrators | Full Control | Allow |\n| SYSTEM | Full Control | Allow |"),

    # 3945: find duplicate files
    _tc(3945, "Are there any duplicate files in my Downloads?",
        "THOUGHT: G:find duplicates in Downloads | H:none | N:hash comparison | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem ~/Downloads -File -Recurse | Get-FileHash -Algorithm MD5 | Group-Object Hash | Where-Object { $_.Count -gt 1 } | ForEach-Object { $_.Group | Select-Object Hash,Path } | Format-Table -AutoSize\"}\n"
        "OBSERVATION: Hash                             Path\n----                             ----\nA1B2C3D4E5F6A1B2C3D4E5F6A1B2C3D4 C:\\Users\\treyd\\Downloads\\report.pdf\nA1B2C3D4E5F6A1B2C3D4E5F6A1B2C3D4 C:\\Users\\treyd\\Downloads\\report (1).pdf\nF6E5D4C3B2A1F6E5D4C3B2A1F6E5D4C3 C:\\Users\\treyd\\Downloads\\setup.exe\nF6E5D4C3B2A1F6E5D4C3B2A1F6E5D4C3 C:\\Users\\treyd\\Downloads\\setup (2).exe\n"
        "ANSWER: Found **2 sets** of duplicate files:\n\n1. `report.pdf` = `report (1).pdf`\n2. `setup.exe` = `setup (2).exe`\n\nSafe to delete the `(1)` and `(2)` copies."),

    # 3946: move files by type
    _tc(3946, "Move all images from Downloads to Pictures",
        "THOUGHT: G:move images Downloads→Pictures | H:image extensions | N:file move | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$imgs = Get-ChildItem ~/Downloads -Include *.jpg,*.jpeg,*.png,*.gif,*.bmp,*.webp -File; $imgs | Move-Item -Destination ~/Pictures -Force; \\\"Moved $($imgs.Count) images\\\"\"}\n"
        "OBSERVATION: Moved 23 images\n"
        "ANSWER: Moved **23 images** from Downloads to Pictures."),

    # 3947: check folder size
    _tc(3947, "How big is the sovereign folder?",
        "THOUGHT: G:folder size of sovereign | H:~/Desktop/sovereign | N:size calculation | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$size = (Get-ChildItem ~/Desktop/sovereign -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum; $count = (Get-ChildItem ~/Desktop/sovereign -Recurse -File -ErrorAction SilentlyContinue).Count; \\\"$([math]::Round($size/1GB, 2)) GB ($count files)\\\"\"}\n"
        "OBSERVATION: 15.73 GB (2847 files)\n"
        "ANSWER: The sovereign folder is **15.73 GB** across **2,847 files**."),

    # 3948: create a symlink
    _tc(3948, "Create a shortcut to the sovereign folder on my desktop",
        "THOUGHT: G:create symlink/shortcut to sovereign | H:desktop | N:symlink | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$ws = New-Object -ComObject WScript.Shell; $sc = $ws.CreateShortcut(\\\"$env:USERPROFILE\\\\Desktop\\\\Sovereign.lnk\\\"); $sc.TargetPath = \\\"$env:USERPROFILE\\\\Desktop\\\\sovereign\\\"; $sc.Save(); echo 'Shortcut created'\"}\n"
        "OBSERVATION: Shortcut created\n"
        "ANSWER: Created **Sovereign.lnk** shortcut on your Desktop."),

    # 3949: read a specific line range from a file
    _tc(3949, "Show me lines 50-60 of react.py",
        "THOUGHT: G:read lines 50-60 of react.py | H:sovereign_titan/agents/react.py | N:partial file read | T:file_read\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \"sovereign_titan/agents/react.py\", \"start_line\": 50, \"end_line\": 60}\n"
        "OBSERVATION:     def _select_system_prompt(self, user_input: str) -> str:\n        \"\"\"Select the appropriate system prompt based on task type.\"\"\"\n        classified = self._classify_task(user_input)\n        if classified == 'tool_calling':\n            return self._tool_calling_prompt\n        elif classified == 'reasoning':\n            return self._reasoning_prompt\n        elif classified == 'coding':\n            return self._coding_prompt\n        return self._tool_calling_prompt\n"
        "ANSWER: Lines 50-60 of `react.py`:\n\n```python\ndef _select_system_prompt(self, user_input: str) -> str:\n    \"\"\"Select the appropriate system prompt based on task type.\"\"\"\n    classified = self._classify_task(user_input)\n    if classified == 'tool_calling':\n        return self._tool_calling_prompt\n    elif classified == 'reasoning':\n        return self._reasoning_prompt\n    elif classified == 'coding':\n        return self._coding_prompt\n    return self._tool_calling_prompt\n```\n\nThis is the system prompt router — picks tool_calling, reasoning, or coding based on task classification."),

    # 3950: write content to a new file
    _tc(3950, "Create a .env file with DATABASE_URL and SECRET_KEY placeholders",
        "THOUGHT: G:create .env file | H:placeholder values | N:file write | T:file_write\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \".env\", \"content\": \"# Environment Variables\\nDATABASE_URL=postgresql://user:password@localhost:5432/mydb\\nSECRET_KEY=change-me-to-a-random-string\\nDEBUG=true\\nPORT=8000\\n\"}\n"
        "OBSERVATION: Written 121 bytes to .env\n"
        "ANSWER: Created `.env` file:\n\n```env\nDATABASE_URL=postgresql://user:password@localhost:5432/mydb\nSECRET_KEY=change-me-to-a-random-string\nDEBUG=true\nPORT=8000\n```\n\nRemember to update the placeholder values."),

    # 3951: delete old log files
    _tc(3951, "Delete log files older than 7 days in the logs folder",
        "THOUGHT: G:delete old logs | H:>7 days threshold | N:file cleanup | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$old = Get-ChildItem ./logs -Filter *.log -File | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-7) }; $old | Remove-Item -Force; \\\"Deleted $($old.Count) log files\\\"\"}\n"
        "OBSERVATION: Deleted 12 log files\n"
        "ANSWER: Deleted **12 log files** older than 7 days from the logs folder."),

    # 3952: compare two files
    _tc(3952, "Are config.json and config.backup.json different?",
        "THOUGHT: G:diff two config files | H:config.json vs config.backup.json | N:file comparison | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$diff = Compare-Object (Get-Content config.json) (Get-Content config.backup.json); if ($diff) { \\\"$($diff.Count) differences found:\\\"; $diff | Format-Table -AutoSize } else { 'Files are identical' }\"}\n"
        "OBSERVATION: 2 differences found:\nInputObject                          SideIndicator\n-----------                          -------------\n  \"model_path\": \"models/qwen2.5-14b\" =>\n  \"model_path\": \"models/qwen2.5-7b\"  <=\n"
        "ANSWER: **1 difference** found:\n\n| Setting | config.json | config.backup.json |\n|---------|-------------|--------------------|\n| model_path | qwen2.5-14b | qwen2.5-7b |\n\nThe backup still points to the older 7B model."),

    # 3953: find recently modified files
    _tc(3953, "What files did I change today in the sovereign folder?",
        "THOUGHT: G:today's modified files | H:sovereign folder | N:recent files | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem ~/Desktop/sovereign -Recurse -File | Where-Object { $_.LastWriteTime.Date -eq (Get-Date).Date } | Sort-Object LastWriteTime -Descending | Select-Object LastWriteTime,@{N='SizeKB';E={[math]::Round($_.Length/1KB,1)}},Name | Format-Table -AutoSize\"}\n"
        "OBSERVATION: LastWriteTime        SizeKB Name\n-------------        ------ ----\n3/7/2025 3:45:00 PM    12.3 react.py\n3/7/2025 3:30:00 PM     4.1 prompts.py\n3/7/2025 2:15:00 PM     8.7 test_app_discovery.py\n3/7/2025 1:00:00 PM     2.4 r5_tool_calling_46.py\n3/7/2025 12:30:00 PM    2.3 r5_tool_calling_45.py\n"
        "ANSWER: **5 files** modified today:\n\n| Time | File | Size |\n|------|------|------|\n| 3:45 PM | react.py | 12.3 KB |\n| 3:30 PM | prompts.py | 4.1 KB |\n| 2:15 PM | test_app_discovery.py | 8.7 KB |\n| 1:00 PM | r5_tool_calling_46.py | 2.4 KB |\n| 12:30 PM | r5_tool_calling_45.py | 2.3 KB |"),

    # 3954: copy file to another location
    _tc(3954, "Copy the model config to a backup",
        "THOUGHT: G:backup model config | H:config.json | N:file copy | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Copy-Item config.json config.backup.json -Force; echo 'Copied config.json -> config.backup.json'\"}\n"
        "OBSERVATION: Copied config.json -> config.backup.json\n"
        "ANSWER: Backed up `config.json` to `config.backup.json`."),

    # 3955: search file contents
    _tc(3955, "Find all files that import torch in the sovereign_titan folder",
        "THOUGHT: G:find files importing torch | H:sovereign_titan/ | N:content search | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem sovereign_titan -Recurse -Include *.py | Select-String -Pattern 'import torch' -SimpleMatch | Select-Object -Unique Path | ForEach-Object { $_.Path -replace [regex]::Escape((Get-Location).Path + '\\\\'), '' }\"}\n"
        "OBSERVATION: sovereign_titan\\cognitive\\model_nexus.py\nsovereign_titan\\routing\\embeddings.py\nsovereign_titan\\tools\\verify_screen.py\n"
        "ANSWER: **3 files** import torch:\n\n1. `sovereign_titan/cognitive/model_nexus.py`\n2. `sovereign_titan/routing/embeddings.py`\n3. `sovereign_titan/tools/verify_screen.py`"),

    # 3956: tail a log file
    _tc(3956, "Show me the last 5 lines of the server log",
        "THOUGHT: G:last 5 lines of server log | H:likely logs/server.log | N:tail file | T:file_read\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \"logs/server.log\", \"start_line\": -5}\n"
        "OBSERVATION: 2025-03-07 15:30:00 INFO [uvicorn] 200 POST /v1/chat/completions 1.24s\n2025-03-07 15:30:15 INFO [uvicorn] 200 POST /v1/chat/completions 0.98s\n2025-03-07 15:31:00 INFO [uvicorn] 200 GET /health 0.01s\n2025-03-07 15:32:00 WARNING [model_nexus] KV cache 78% full, consider clearing\n2025-03-07 15:32:30 INFO [uvicorn] 200 POST /v1/chat/completions 1.55s\n"
        "ANSWER: Last 5 lines of server log:\n\n```\n15:30:00 INFO  200 POST /v1/chat/completions 1.24s\n15:30:15 INFO  200 POST /v1/chat/completions 0.98s\n15:31:00 INFO  200 GET /health 0.01s\n15:32:00 WARN  KV cache 78% full\n15:32:30 INFO  200 POST /v1/chat/completions 1.55s\n```\n\nNote: KV cache is 78% full — may want to restart the server soon."),

    # 3957: empty the recycle bin
    _tc(3957, "Empty my recycle bin",
        "THOUGHT: G:empty recycle bin | H:none | N:cleanup | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Clear-RecycleBin -Force -ErrorAction SilentlyContinue; echo 'Recycle Bin emptied'\"}\n"
        "OBSERVATION: Recycle Bin emptied\n"
        "ANSWER: Recycle Bin emptied."),

    # 3958: check file encoding
    _tc(3958, "What encoding is prompts.py using?",
        "THOUGHT: G:check file encoding | H:prompts.py | N:encoding detection | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$bytes = [System.IO.File]::ReadAllBytes('sovereign_titan/agents/prompts.py'); if ($bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) { 'UTF-8 with BOM' } elseif ($bytes[0] -eq 0xFF -and $bytes[1] -eq 0xFE) { 'UTF-16 LE' } else { 'UTF-8 (no BOM)' }\"}\n"
        "OBSERVATION: UTF-8 (no BOM)\n"
        "ANSWER: `prompts.py` is encoded as **UTF-8 (no BOM)** — the standard for Python files."),

    # 3959: count lines of code
    _tc(3959, "How many lines of Python code are in the sovereign_titan package?",
        "THOUGHT: G:count Python LOC | H:sovereign_titan/ | N:line count | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$files = Get-ChildItem sovereign_titan -Recurse -Include *.py; $total = ($files | Get-Content | Measure-Object -Line).Lines; $fileCount = $files.Count; \\\"$fileCount files, $total lines\\\"\"}\n"
        "OBSERVATION: 48 files, 12847 lines\n"
        "ANSWER: The `sovereign_titan` package has **12,847 lines** of Python across **48 files**."),
]
