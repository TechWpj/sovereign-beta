"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 48).

Nums 3940-3959 (20 examples).
Focus: file management, compression, permissions, directory operations.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt

EXAMPLES: List[Dict] = [

    # 3940: zip a folder
    _tc(3940, "Zip up my Documents/reports folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- Compress-Archive is a standard PowerShell cmdlet\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Compress-Archive. (Risk: Low, Time: Medium)\n"
        "Option B: code_execute with zipfile module. (Risk: Low, more code)\n"
        "Selection: Option A --- Compress-Archive handles directory compression natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates reports.zip and reports its size in MB.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Compress-Archive -Path ~/Documents/reports -DestinationPath ~/Documents/reports.zip -Force; (Get-Item ~/Documents/reports.zip).Length / 1MB | ForEach-Object { [math]::Round($_, 1) }\"}"),

    # 3941: extract a zip
    _tc(3941, "Extract the archive on my desktop called backup.zip",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- Expand-Archive is a standard PowerShell cmdlet\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Expand-Archive + count items. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with zipfile. (Risk: Low, more code)\n"
        "Selection: Option A --- Expand-Archive handles extraction natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Extracts to ~/Desktop/backup/ and returns item count.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Expand-Archive -Path ~/Desktop/backup.zip -DestinationPath ~/Desktop/backup -Force; Get-ChildItem ~/Desktop/backup | Measure-Object | Select-Object -ExpandProperty Count\"}"),

    # 3942: rename multiple files
    _tc(3942, "Rename all .txt files in Downloads to have a .md extension",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- batch rename with Rename-Item is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem + Rename-Item with regex replace. (Risk: Low, Time: Fast)\n"
        "Option B: shell with ren *.txt *.md. (Risk: Low, less control)\n"
        "Selection: Option A --- PowerShell pipeline gives count and regex-based extension swap.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns count of files renamed from .txt to .md.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$files = Get-ChildItem ~/Downloads/*.txt; $files | Rename-Item -NewName { $_.Name -replace '\\\\.txt$','.md' }; \\\"Renamed $($files.Count) files\\\"\"}"),

    # 3943: create directory structure
    _tc(3943, "Create a project folder structure for a new Python app called 'analyzer'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- directory creation is a standard operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with New-Item for directories and files in one pipeline. (Risk: Low, Time: Fast)\n"
        "Option B: shell with mkdir for each directory separately. (Risk: Low, more commands)\n"
        "Selection: Option A --- ForEach-Object pipeline creates everything in one shot.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates analyzer/ with src/, tests/, docs/, data/ dirs and init files.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$base = '~/Desktop/analyzer'; @('src','tests','docs','data') | ForEach-Object { New-Item -ItemType Directory -Path \\\"$base/$_\\\" -Force | Out-Null }; @('src/__init__.py','src/main.py','tests/__init__.py','tests/test_main.py','README.md','requirements.txt','.gitignore') | ForEach-Object { New-Item -ItemType File -Path \\\"$base/$_\\\" -Force | Out-Null }; Get-ChildItem $base -Recurse | Select-Object FullName\"}"),

    # 3944: check file permissions
    _tc(3944, "Who has access to config.json in the sovereign folder?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file ACLs are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Acl and expand Access entries. (Risk: Low, Time: Fast)\n"
        "Option B: shell with icacls. (Risk: Low, less structured output)\n"
        "Selection: Option A --- Get-Acl returns structured identity/rights/type objects.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns ACL entries with identity, rights, and access control type.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Acl ~/Desktop/sovereign/config.json | Select-Object -ExpandProperty Access | Select-Object IdentityReference,FileSystemRights,AccessControlType | Format-Table -AutoSize\"}"),

    # 3945: find duplicate files
    _tc(3945, "Are there any duplicate files in my Downloads?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file hashes are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-FileHash + Group-Object to find duplicates. (Risk: Low, Time: Medium)\n"
        "Option B: code_execute with hashlib. (Risk: Low, more code)\n"
        "Selection: Option A --- PowerShell pipeline handles hashing and grouping natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns groups of files with matching MD5 hashes.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem ~/Downloads -File -Recurse | Get-FileHash -Algorithm MD5 | Group-Object Hash | Where-Object { $_.Count -gt 1 } | ForEach-Object { $_.Group | Select-Object Hash,Path } | Format-Table -AutoSize\"}"),

    # 3946: move files by type
    _tc(3946, "Move all images from Downloads to Pictures",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- file move is a standard operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem -Include for image extensions + Move-Item. (Risk: Low, Time: Fast)\n"
        "Option B: shell with robocopy /MOV. (Risk: Low, overkill for simple move)\n"
        "Selection: Option A --- PowerShell -Include handles multiple extensions cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns count of image files moved.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$imgs = Get-ChildItem ~/Downloads -Include *.jpg,*.jpeg,*.png,*.gif,*.bmp,*.webp -File; $imgs | Move-Item -Destination ~/Pictures -Force; \\\"Moved $($imgs.Count) images\\\"\"}"),

    # 3947: check folder size
    _tc(3947, "How big is the sovereign folder?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- folder size is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem -Recurse + Measure-Object for total size. (Risk: Low, Time: Medium)\n"
        "Option B: shell with robocopy /L for size estimate. (Risk: Low, less precise)\n"
        "Selection: Option A --- Measure-Object -Sum gives exact byte count and file count.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns total size in GB and file count.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$size = (Get-ChildItem ~/Desktop/sovereign -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum; $count = (Get-ChildItem ~/Desktop/sovereign -Recurse -File -ErrorAction SilentlyContinue).Count; \\\"$([math]::Round($size/1GB, 2)) GB ($count files)\\\"\"}"),

    # 3948: create a symlink
    _tc(3948, "Create a shortcut to the sovereign folder on my desktop",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- WScript.Shell shortcut creation is well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with WScript.Shell COM object for .lnk shortcut. (Risk: Low, Time: Fast)\n"
        "Option B: shell with New-Item -ItemType SymbolicLink. (Risk: Low, needs admin)\n"
        "Selection: Option A --- COM shortcut works without admin elevation.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates Sovereign.lnk on the Desktop pointing to the sovereign folder.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$ws = New-Object -ComObject WScript.Shell; $sc = $ws.CreateShortcut(\\\"$env:USERPROFILE\\\\Desktop\\\\Sovereign.lnk\\\"); $sc.TargetPath = \\\"$env:USERPROFILE\\\\Desktop\\\\sovereign\\\"; $sc.Save(); echo 'Shortcut created'\"}"),

    # 3949: read a specific line range from a file
    _tc(3949, "Show me lines 50-60 of react.py",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read with start_line and end_line parameters. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-Content -TotalCount + Select-Object -Skip. (Risk: Low, more complex)\n"
        "Selection: Option A --- file_read supports line range parameters natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns lines 50-60 of react.py showing code content.\n\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \"sovereign_titan/agents/react.py\", \"start_line\": 50, \"end_line\": 60}"),

    # 3950: write content to a new file
    _tc(3950, "Create a .env file with DATABASE_URL and SECRET_KEY placeholders",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- file writing is a standard operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with placeholder environment variables. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Out-File. (Risk: Low, quoting issues)\n"
        "Selection: Option A --- file_write is the dedicated tool for writing file contents.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates .env file with 4 placeholder variables.\n\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \".env\", \"content\": \"# Environment Variables\\nDATABASE_URL=postgresql://user:password@localhost:5432/mydb\\nSECRET_KEY=change-me-to-a-random-string\\nDEBUG=true\\nPORT=8000\\n\"}"),

    # 3951: delete old log files
    _tc(3951, "Delete log files older than 7 days in the logs folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- file deletion with age filter is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem + Where-Object for age + Remove-Item. (Risk: Low, Time: Fast)\n"
        "Option B: shell with forfiles /D -7 /C del. (Risk: Low, less control)\n"
        "Selection: Option A --- PowerShell pipeline gives precise age filtering with count.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns count of log files deleted.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$old = Get-ChildItem ./logs -Filter *.log -File | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-7) }; $old | Remove-Item -Force; \\\"Deleted $($old.Count) log files\\\"\"}"),

    # 3952: compare two files
    _tc(3952, "Are config.json and config.backup.json different?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Compare-Object on file contents. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with json diff. (Risk: Low, more structured but heavier)\n"
        "Selection: Option A --- Compare-Object gives quick line-level diff with side indicators.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns differing lines with <= (left) and => (right) indicators.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$diff = Compare-Object (Get-Content config.json) (Get-Content config.backup.json); if ($diff) { \\\"$($diff.Count) differences found:\\\"; $diff | Format-Table -AutoSize } else { 'Files are identical' }\"}"),

    # 3953: find recently modified files
    _tc(3953, "What files did I change today in the sovereign folder?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file modification times are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem filtered by today's date. (Risk: Low, Time: Fast)\n"
        "Option B: shell with git status. (Risk: Low, only shows git-tracked changes)\n"
        "Selection: Option A --- filesystem query catches all modifications regardless of git.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns files modified today with timestamps, sizes, and names.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem ~/Desktop/sovereign -Recurse -File | Where-Object { $_.LastWriteTime.Date -eq (Get-Date).Date } | Sort-Object LastWriteTime -Descending | Select-Object LastWriteTime,@{N='SizeKB';E={[math]::Round($_.Length/1KB,1)}},Name | Format-Table -AutoSize\"}"),

    # 3954: copy file to another location
    _tc(3954, "Copy the model config to a backup",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- file copy is a standard operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Copy-Item -Force. (Risk: Low, Time: Fast)\n"
        "Option B: shell with robocopy for single file. (Risk: Low, overkill)\n"
        "Selection: Option A --- Copy-Item is the right tool for single-file copy.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Copies config.json to config.backup.json.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Copy-Item config.json config.backup.json -Force; echo 'Copied config.json -> config.backup.json'\"}"),

    # 3955: search file contents
    _tc(3955, "Find all files that import torch in the sovereign_titan folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Select-String for 'import torch' across .py files. (Risk: Low, Time: Fast)\n"
        "Option B: shell with grep -rn. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Select-String gives unique file paths with PowerShell formatting.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns unique file paths containing 'import torch'.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem sovereign_titan -Recurse -Include *.py | Select-String -Pattern 'import torch' -SimpleMatch | Select-Object -Unique Path | ForEach-Object { $_.Path -replace [regex]::Escape((Get-Location).Path + '\\\\'), '' }\"}"),

    # 3956: tail a log file
    _tc(3956, "Show me the last 5 lines of the server log",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- log contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read with start_line -5 to get the tail. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-Content -Tail 5. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_read with negative offset reads from the end.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns last 5 log entries with timestamps and messages.\n\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \"logs/server.log\", \"start_line\": -5}"),

    # 3957: empty the recycle bin
    _tc(3957, "Empty my recycle bin",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- Clear-RecycleBin is a standard PowerShell cmdlet\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Clear-RecycleBin -Force. (Risk: Low, Time: Fast)\n"
        "Option B: shell with rd /S /Q on recycle bin path. (Risk: Medium, less safe)\n"
        "Selection: Option A --- Clear-RecycleBin is the official cmdlet for this operation.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Empties the recycle bin silently.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Clear-RecycleBin -Force -ErrorAction SilentlyContinue; echo 'Recycle Bin emptied'\"}"),

    # 3958: check file encoding
    _tc(3958, "What encoding is prompts.py using?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file encoding is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with byte-level BOM detection. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with chardet. (Risk: Low, heavier dependency)\n"
        "Selection: Option A --- BOM byte check is fast and covers UTF-8, UTF-16 LE/BE.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 'UTF-8 (no BOM)' since Python files typically use UTF-8.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$bytes = [System.IO.File]::ReadAllBytes('sovereign_titan/agents/prompts.py'); if ($bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) { 'UTF-8 with BOM' } elseif ($bytes[0] -eq 0xFF -and $bytes[1] -eq 0xFE) { 'UTF-16 LE' } else { 'UTF-8 (no BOM)' }\"}"),

    # 3959: count lines of code
    _tc(3959, "How many lines of Python code are in the sovereign_titan package?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- line counts are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem + Get-Content + Measure-Object -Line. (Risk: Low, Time: Fast)\n"
        "Option B: shell with cloc if installed. (Risk: Medium, may not be available)\n"
        "Selection: Option A --- PowerShell pipeline gives total lines and file count without external tools.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns file count and total line count.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$files = Get-ChildItem sovereign_titan -Recurse -Include *.py; $total = ($files | Get-Content | Measure-Object -Line).Lines; $fileCount = $files.Count; \\\"$fileCount files, $total lines\\\"\"}"),
]
