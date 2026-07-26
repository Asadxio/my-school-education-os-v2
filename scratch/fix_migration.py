import re
path = 'alembic/versions/8a2f6bf2fe00_phase_4_3_multi_tenant_and_audit_columns.py'
with open(path, 'r') as f:
    content = f.read()

content = re.sub(
    r"sa\.Column\('tenant_id', sa\.String\(\), nullable=False\)",
    r"sa.Column('tenant_id', sa.String(), nullable=False, server_default='default')",
    content
)

with open(path, 'w') as f:
    f.write(content)
