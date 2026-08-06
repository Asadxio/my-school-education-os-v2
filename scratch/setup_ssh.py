import subprocess

pub_key = open(r'C:\Users\xioas\.ssh\id_rsa.pub').read().strip()
az = subprocess.check_output(['aws', 'ec2', 'describe-instances', '--instance-ids', 'i-05e5746ebc4c81a2b', '--query', 'Reservations[0].Instances[0].Placement.AvailabilityZone', '--output', 'text']).decode().strip()

print(f'Pushing ephemeral key via EC2 Instance Connect to AZ: {az}...')
out = subprocess.check_output(['aws', 'ec2-instance-connect', 'send-ssh-public-key', '--instance-id', 'i-05e5746ebc4c81a2b', '--instance-os-user', 'ubuntu', '--ssh-public-key', r'file://C:\Users\xioas\.ssh\id_rsa.pub', '--availability-zone', az]).decode()
print('EC2 Instance Connect:', out)

remote_cmd = f"echo '{pub_key}' >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys && echo SUCCESS_PERMANENT"
res = subprocess.check_output(['ssh', '-i', r'C:\Users\xioas\.ssh\id_rsa', '-o', 'StrictHostKeyChecking=no', '-o', 'UserKnownHostsFile=NUL', 'ubuntu@52.66.214.67', remote_cmd], stdin=subprocess.DEVNULL, stderr=subprocess.STDOUT).decode()
print('SSH Setup Result:', res)

test_res = subprocess.check_output(['ssh', '-i', r'C:\Users\xioas\.ssh\id_rsa', '-o', 'StrictHostKeyChecking=no', '-o', 'UserKnownHostsFile=NUL', 'ubuntu@52.66.214.67', 'docker ps --format "table {{.Names}}\t{{.Status}}"'], stdin=subprocess.DEVNULL, stderr=subprocess.STDOUT).decode()
print('Permanent SSH Test (docker ps):')
print(test_res)
