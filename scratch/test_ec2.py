import subprocess

az = subprocess.check_output(['aws', 'ec2', 'describe-instances', '--instance-ids', 'i-05e5746ebc4c81a2b', '--query', 'Reservations[0].Instances[0].Placement.AvailabilityZone', '--output', 'text']).decode().strip()
print(f"Pushing key to AZ: {az}...")
subprocess.run(['aws', 'ec2-instance-connect', 'send-ssh-public-key', '--instance-id', 'i-05e5746ebc4c81a2b', '--instance-os-user', 'ubuntu', '--ssh-public-key', r'file://C:\Users\xioas\.ssh\id_rsa.pub', '--availability-zone', az], check=True)

pub_key = open(r'C:\Users\xioas\.ssh\id_rsa.pub').read().strip()
cmd = f"echo '{pub_key}' >> ~/.ssh/authorized_keys && sort -u ~/.ssh/authorized_keys -o ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys && echo AUTHORIZED_KEYS_UPDATED"

res = subprocess.check_output(['ssh', '-i', r'C:\Users\xioas\.ssh\id_rsa', '-o', 'StrictHostKeyChecking=no', 'ubuntu@52.66.214.67', cmd], stdin=subprocess.DEVNULL).decode()
print("Setup Result:", res)

ps = subprocess.check_output(['ssh', '-i', r'C:\Users\xioas\.ssh\id_rsa', '-o', 'StrictHostKeyChecking=no', 'ubuntu@52.66.214.67', 'docker ps --format "table {{.Names}}\t{{.Status}}"'], stdin=subprocess.DEVNULL).decode()
print("=== DOCKER CONTAINERS ON EC2 ===")
print(ps)
