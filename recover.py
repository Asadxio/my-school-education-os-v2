import json
import os
import sys

transcript_path = r"C:\Users\xioas\.gemini\antigravity\brain\dbcaf82d-6aa9-4637-89ca-25c6972feebd\.system_generated\logs\transcript_full.jsonl"
target_dir = r"C:\Users\xioas\antigravity\silly-volta".replace('\\', '/')

files = {}

with open(transcript_path, 'r', encoding='utf-8') as f:
    for line in f:
        try:
            step = json.loads(line)
        except:
            continue
            
        if "tool_calls" in step and step["tool_calls"]:
            for tool_call in step["tool_calls"]:
                name = tool_call.get("name")
                args = tool_call.get("args", {})
                
                if name == "write_to_file":
                    target_file = args.get("TargetFile")
                    if target_file:
                        target_file = target_file.replace('\\', '/')
                        if target_file.startswith(target_dir):
                            files[target_file] = args.get("CodeContent", "")
                        
                elif name == "replace_file_content":
                    target_file = args.get("TargetFile")
                    if target_file:
                        target_file = target_file.replace('\\', '/')
                        if target_file in files:
                            content = files[target_file]
                            target_content = args.get("TargetContent", "")
                            replacement_content = args.get("ReplacementContent", "")
                            if target_content in content:
                                files[target_file] = content.replace(target_content, replacement_content)

count = 0
for filepath, content in files.items():
    if "src/domain" in filepath:
        # Save correctly
        local_path = filepath.replace(target_dir + "/", "").replace("/", "\\")
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        with open(local_path, "w", encoding="utf-8") as out:
            out.write(content)
        count += 1
            
print(f"Recovered {count} files.")
