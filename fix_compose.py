import yaml

def update_compose():
    with open('docker-compose.yml', 'r') as f:
        compose = yaml.safe_load(f)

    # Add healthcheck to postgres
    if 'postgres' in compose['services']:
        compose['services']['postgres']['healthcheck'] = {
            'test': ["CMD-SHELL", "pg_isready -U core -d core_db"],
            'interval': '5s',
            'timeout': '5s',
            'retries': 5
        }

    # Add healthcheck to kafka
    if 'kafka' in compose['services']:
        compose['services']['kafka']['healthcheck'] = {
            'test': ["CMD-SHELL", "kafka-topics --bootstrap-server localhost:9092 --list"],
            'interval': '10s',
            'timeout': '10s',
            'retries': 10
        }

    # Update depends_on for services
    for service_name, service_def in compose['services'].items():
        if 'depends_on' in service_def:
            depends_on = service_def['depends_on']
            new_depends = {}
            if isinstance(depends_on, list):
                for dep in depends_on:
                    if dep == 'postgres':
                        new_depends[dep] = {'condition': 'service_healthy'}
                    elif dep == 'kafka':
                        new_depends[dep] = {'condition': 'service_healthy'}
                    else:
                        new_depends[dep] = {'condition': 'service_started'}
            elif isinstance(depends_on, dict):
                new_depends = depends_on
                if 'postgres' in new_depends and new_depends['postgres'].get('condition') != 'service_healthy':
                    new_depends['postgres']['condition'] = 'service_healthy'
                if 'kafka' in new_depends and new_depends['kafka'].get('condition') != 'service_healthy':
                    new_depends['kafka']['condition'] = 'service_healthy'
            
            service_def['depends_on'] = new_depends

    with open('docker-compose.yml', 'w') as f:
        yaml.dump(compose, f, sort_keys=False, default_flow_style=False)

if __name__ == '__main__':
    update_compose()
