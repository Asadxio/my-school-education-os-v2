import subprocess, sys

cmd = sys.argv[1] if len(sys.argv) > 1 else "docker ps"

out_file = r"c:\Users\xioas\OneDrive\Desktop\silly-volta\scratch\ec2_out.txt"

try:
    ssh_cmd = f'aws ec2-instance-connect ssh --instance-id i-05e5746ebc4c81a2b --os-user ubuntu --private-key-file C:/Users/xioas/.ssh/id_rsa --connection-type direct'
    res = subprocess.run(ssh_cmd, shell=True, capture_output=True, text=True)
    
    with open(out_file, 'w') as f:
        f.write("=== STDOUT ===\n" + str(res.stdout) + "\n=== STDERR ===\n" + str(res.stderr) + "\nEXIT CODE: " + str(res.returncode) + "\n")
except Exception as e:
    with open(out_file, 'w') as f:
        f.write("ERROR: " + str(e) + "\n")

