import boto3, sys, time

cmd = sys.argv[1] if len(sys.argv) > 1 else 'docker ps --format "table {{.Names}}\t{{.Status}}"'

ssm = boto3.client('ssm', region_name='ap-south-1')

print(f"Executing remote SSM command on i-05e5746ebc4c81a2b: {cmd}...")
response = ssm.send_command(
    InstanceIds=['i-05e5746ebc4c81a2b'],
    DocumentName='AWS-RunShellScript',
    Parameters={'commands': [cmd]}
)

command_id = response['Command']['CommandId']
print(f"CommandId: {command_id}. Waiting for output...")

time.sleep(2)

for _ in range(15):
    output = ssm.get_command_invocation(
        CommandId=command_id,
        InstanceId='i-05e5746ebc4c81a2b'
    )
    status = output['Status']
    if status in ['Success', 'Failed', 'TimedOut', 'Cancelled']:
        print(f"=== SSM STATUS: {status} ===")
        print(output.get('StandardOutputContent', ''))
        if output.get('StandardErrorContent'):
            print("=== STDERR ===")
            print(output['StandardErrorContent'])
        break
    time.sleep(1)
