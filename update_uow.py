import os

uow_content = """from typing import Callable, Any, TypeVar, Generic
from contextlib import contextmanager
from sqlalchemy.orm import Session
from src.shared.events.outbox import SessionLocal

T = TypeVar('T')

class UnitOfWork:
    def __init__(self, session_factory: Callable[[], Session] = SessionLocal):
        self.session_factory = session_factory
        self.session: Session = None
        
    def __enter__(self):
        self.session = self.session_factory()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.rollback()
        self.session.close()
        
    def commit(self):
        self.session.commit()
        
    def rollback(self):
        self.session.rollback()

class TransactionManager:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        
    def execute_in_transaction(self, operation: Callable[[Session], T]) -> T:
        with self.uow as uow:
            try:
                result = operation(uow.session)
                uow.commit()
                return result
            except Exception as e:
                uow.rollback()
                raise e
"""

with open("src/shared/unit_of_work.py", "w") as f:
    f.write(uow_content)

print("UOW generated successfully.")
