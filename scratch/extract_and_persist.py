import json
import os
import re

app_data_dir = r"C:\Users\xioas\.gemini\antigravity"
conversation_id = "17446cbf-faf9-46ca-bdff-e2d6ad7288c5"
transcript_path = os.path.join(app_data_dir, "brain", conversation_id, ".system_generated", "logs", "transcript_full.jsonl")

def extract_json():
    print(f"Reading transcript from {transcript_path}...")
    if not os.path.exists(transcript_path):
        print("Transcript file not found!")
        return None
        
    with open(transcript_path, "r", encoding="utf-8") as f:
        for line in f:
            try:
                step = json.loads(line)
                content = step.get("content", "")
                if "service_account" in content and "private_key" in content:
                    # Find JSON block
                    match = re.search(r"\{[^{]*\"type\"\s*:\s*\"service_account\".*\}", content, re.DOTALL)
                    if match:
                        json_str = match.group(0)
                        # Clean up any markdown link formats in strings if injected by parser
                        # e.g. [schooleduos.firebaseapp.com](http://schooleduos.firebaseapp.com/) -> schooleduos.firebaseapp.com
                        json_str = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", json_str)
                        
                        data = json.loads(json_str)
                        return data
            except Exception as e:
                pass
    return None

if __name__ == "__main__":
    data = extract_json()
    if data:
        print("Successfully extracted Service Account JSON!")
        # Serialize to a single-line JSON string
        serialized = json.dumps(data)
        
        # Read current .env
        with open(".env", "r", encoding="utf-8") as f:
            env_content = f.read()
            
        # Remove any existing FIREBASE_SERVICE_ACCOUNT_JSON line
        lines = [line for line in env_content.splitlines() if not line.startswith("FIREBASE_SERVICE_ACCOUNT_JSON=")]
        
        # Append the new one
        lines.append(f"FIREBASE_SERVICE_ACCOUNT_JSON={serialized}")
        
        with open(".env", "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
            
        print("Firebase service account JSON successfully persisted to .env")
    else:
        print("Failed to extract service account JSON from transcript.")
