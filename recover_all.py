import json
import os
import glob

brain_dir = r"C:\Users\xioas\.gemini\antigravity\brain"
target_dir = r"C:\Users\xioas\antigravity\silly-volta".replace('\\', '/')

# Find all transcripts and sort by modified time
transcripts = []
for root, _, _ in os.walk(brain_dir):
    if "transcript_full.jsonl" in _:
        p = os.path.join(root, "transcript_full.jsonl")
        transcripts.append((os.path.getmtime(p), p))
transcripts.sort(key=lambda x: x[0])

files = {}

for _, transcript_path in transcripts:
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
                                    
                    elif name == "multi_replace_file_content":
                        target_file = args.get("TargetFile")
                        if target_file:
                            target_file = target_file.replace('\\', '/')
                            if target_file in files:
                                content = files[target_file]
                                chunks = args.get("ReplacementChunks", [])
                                # Need to apply carefully, but for now just replace in order
                                for chunk in chunks:
                                    tc = chunk.get("TargetContent", "")
                                    rc = chunk.get("ReplacementContent", "")
                                    if tc in content:
                                        content = content.replace(tc, rc)
                                files[target_file] = content

count = 0
for filepath, content in files.items():
    if "src/domain" in filepath:
        local_path = filepath.replace(target_dir + "/", "").replace("/", "\\")
        if os.path.exists(local_path) and os.path.getsize(local_path) == 0:
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            with open(local_path, "w", encoding="utf-8") as out:
                out.write(content)
            count += 1

print(f"Recovered {count} 0-byte files.")
