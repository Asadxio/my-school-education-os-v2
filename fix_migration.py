import os
import re

migration_path = "alembic/versions/aaef011c3d18_refactor_phase_2_with_baseentity_and_.py"

with open(migration_path, "r") as f:
    content = f.read()

# Add inspector import
if "from sqlalchemy.engine.reflection import Inspector" not in content:
    content = content.replace("import sqlalchemy as sa", "import sqlalchemy as sa\nfrom sqlalchemy.engine.reflection import Inspector")

# Find the upgrade function and insert inspector initialization
upgrade_match = re.search(r"def upgrade\(\) -> None:\n(.*?)\n\s+with op.batch_alter_table", content, re.DOTALL)
if upgrade_match and "bind = op.get_bind()" not in content:
    content = content.replace("def upgrade() -> None:", "def upgrade() -> None:\n    bind = op.get_bind()\n    inspector = Inspector.from_engine(bind)")

# Replace batch_op.add_column(sa.Column('COL_NAME', ...)) with existence checks
def add_column_replacer(match):
    table_name = match.group(1)
    col_name = match.group(2)
    rest_of_col = match.group(3)
    return f"""columns = [c['name'] for c in inspector.get_columns('{table_name}')]
        if '{col_name}' not in columns:
            batch_op.add_column(sa.Column('{col_name}', {rest_of_col}))"""

# We need to match the block:
# with op.batch_alter_table('table', schema=None) as batch_op:
#     batch_op.add_column(sa.Column('col', ...))
# We'll parse it line by line and track current table
lines = content.split('\n')
new_lines = []
current_table = None
for line in lines:
    table_match = re.search(r"with op\.batch_alter_table\('(.*?)', schema=None\) as batch_op:", line)
    if table_match:
        current_table = table_match.group(1)
        new_lines.append(line)
        new_lines.append(f"        columns = [c['name'] for c in inspector.get_columns('{current_table}')]")
        continue
    
    col_match = re.search(r"batch_op\.add_column\(sa\.Column\('(.*?)', (.*)\)\)", line)
    if col_match and current_table:
        col_name = col_match.group(1)
        rest = col_match.group(2)
        indent = line[:len(line) - len(line.lstrip())]
        new_lines.append(f"{indent}if '{col_name}' not in columns:")
        new_lines.append(f"{indent}    batch_op.add_column(sa.Column('{col_name}', {rest}))")
        continue

    # Catch alter_column
    alter_match = re.search(r"batch_op\.alter_column\('(.*?)',", line)
    if alter_match and current_table:
        col_name = alter_match.group(1)
        indent = line[:len(line) - len(line.lstrip())]
        new_lines.append(f"{indent}if '{col_name}' in columns:")
        new_lines.append(f"{indent}    {line.lstrip()}")
        continue

    # Drop column
    drop_match = re.search(r"batch_op\.drop_column\('(.*?)'\)", line)
    if drop_match and current_table:
        col_name = drop_match.group(1)
        indent = line[:len(line) - len(line.lstrip())]
        new_lines.append(f"{indent}if '{col_name}' in columns:")
        new_lines.append(f"{indent}    batch_op.drop_column('{col_name}')")
        continue
        
    # create index
    idx_match = re.search(r"batch_op\.create_index\('([^']*)', \['([^']*)'\]", line)
    if idx_match and current_table:
        idx_name = idx_match.group(1)
        col_name = idx_match.group(2)
        indent = line[:len(line) - len(line.lstrip())]
        new_lines.append(f"{indent}if '{col_name}' in columns:")
        new_lines.append(f"{indent}    try: batch_op.create_index('{idx_name}', ['{col_name}'], unique=False) \n{indent}    except: pass")
        continue

    new_lines.append(line)

content = '\n'.join(new_lines)

with open(migration_path, "w") as f:
    f.write(content)

print("Migration updated successfully.")
