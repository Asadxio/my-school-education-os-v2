import subprocess
import time
import requests

def run_cmd(cmd):
    print(f"Running: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error: {result.stderr}")
    return result.stdout

def test_db_crash():
    print("--- Simulating Database Crash ---")
    run_cmd("docker compose stop postgres")
    time.sleep(5)
    run_cmd("docker compose start postgres")
    time.sleep(5)
    
def test_redis_corruption():
    print("--- Simulating Redis Corruption ---")
    run_cmd("docker exec silly-volta-redis-1 rm -f /data/dump.rdb")
    run_cmd("docker compose restart redis")
    time.sleep(5)

def test_full_node_restart():
    print("--- Simulating Full Node Restart ---")
    run_cmd("docker compose restart")
    time.sleep(15)

if __name__ == "__main__":
    test_db_crash()
    test_redis_corruption()
    test_full_node_restart()
    print("Chaos tests completed.")
