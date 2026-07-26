import json

transcript_path = r"C:\Users\xioas\.gemini\antigravity\brain\dbcaf82d-6aa9-4637-89ca-25c6972feebd\.system_generated\logs\transcript_full.jsonl"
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
                if name == "default_api:write_to_file":
                    print(args.get("TargetFile"))
