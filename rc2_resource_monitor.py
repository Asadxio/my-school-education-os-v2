import subprocess
import time
import sys

def main():
    print("Starting Resource Monitor...")
    duration = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    interval = 10
    start_time = time.time()
    
    with open("resource_utilization.txt", "w") as f:
        while time.time() - start_time < duration:
            t = time.strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"\n--- {t} ---\n")
            result = subprocess.run(["docker", "stats", "--no-stream"], capture_output=True, text=True)
            f.write(result.stdout)
            f.flush()
            time.sleep(interval)
            
    print("Resource Monitor completed.")

if __name__ == "__main__":
    main()
