from pydantic import BaseModel, ConfigDict
from typing import TypeVar, Generic, Optional

T = TypeVar("T")
E = TypeVar("E")

class EnterpriseBaseModel(BaseModel):
    """Base model for all enterprise entities and value objects."""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

class Result(Generic[T, E]):
    """A standard Result monad for handling success and failure explicitly."""
    def __init__(self, is_success: bool, value: Optional[T] = None, error: Optional[E] = None):
        if is_success and error is not None:
            raise ValueError("Success result cannot have an error")
        if not is_success and value is not None:
            raise ValueError("Failure result cannot have a value")
            
        self.is_success = is_success
        self.value = value
        self.error = error

    @classmethod
    def ok(cls, value: T) -> 'Result[T, E]':
        return cls(is_success=True, value=value)

    @classmethod
    def fail(cls, error: E) -> 'Result[T, E]':
        return cls(is_success=False, error=error)
