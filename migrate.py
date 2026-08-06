import os
if 'DATABASE_URL' not in os.environ:
    os.environ['DATABASE_URL'] = 'postgresql://core:corepassword@localhost:5432/core_db'
from src.shared.events.outbox import Base as OutboxBase, engine as outbox_engine
from src.shared.events.inbox import InboxMessage
from src.domain.finance.infrastructure.models import Base as FinanceBase
from src.domain.admissions.infrastructure.models import Base as AdmissionsBase
import src.domain.onboarding.infrastructure.models
import src.domain.auth.infrastructure.models
OutboxBase.metadata.create_all(outbox_engine)
FinanceBase.metadata.create_all(outbox_engine)
AdmissionsBase.metadata.create_all(outbox_engine)
print('Tables created!')
