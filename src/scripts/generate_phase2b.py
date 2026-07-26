import os

DOMAINS = {
    "students": {
        "models": ["Student", "Guardian", "StudentDocument"],
        "path": "src/domain/students"
    },
    "admissions": {
        "models": ["Applicant", "ApplicantDocument"],
        "path": "src/domain/admissions"
    },
    "academic": {
        "models": ["AcademicYear", "AcademicSession", "Campus", "AcademicClass", "AcademicSection", "Subject"],
        "path": "src/domain/academics"
    },
    "finance": {
        "models": ["FeeCategory", "FeePlan", "FeePlanItem"],
        "path": "src/domain/finance"
    }
}

SCHEMA_TEMPLATE = """from typing import Optional, List, Any
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class PaginationParams(BaseModel):
    skip: int = Field(0, ge=0)
    limit: int = Field(100, ge=1, le=1000)

{schemas}
"""

DTO_TEMPLATE = """
class {name}Create(BaseModel):
    # TODO: Add fields
    tenant_id: Optional[str] = None

class {name}Update(BaseModel):
    # TODO: Add fields
    pass

class {name}Response(BaseModel):
    id: str
    tenant_id: str
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
"""

SERVICE_TEMPLATE = """from typing import List, Optional
from src.shared.unit_of_work import UnitOfWork
from src.shared.auth.tenant import TenantContext
from src.domain.{domain_name}.application.schemas import {schemas_imports}
from src.domain.{domain_name}.infrastructure.models import {model_imports}
from src.shared.repository import BaseRepository

{services}
"""

SINGLE_SERVICE_TEMPLATE = """
class {name}Service:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        
    def create(self, dto: {name}Create) -> {name}Response:
        with self.uow:
            repo = BaseRepository(self.uow.session, {name}DB)
            entity = {name}DB(**dto.model_dump(exclude_unset=True))
            repo.add(entity)
            self.uow.commit()
            return {name}Response.model_validate(entity)
            
    def get(self, id: str) -> Optional[{name}Response]:
        with self.uow:
            repo = BaseRepository(self.uow.session, {name}DB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            return {name}Response.model_validate(entity)
            
    def list(self, skip: int = 0, limit: int = 100) -> List[{name}Response]:
        with self.uow:
            repo = BaseRepository(self.uow.session, {name}DB)
            entities = repo.get_all(skip=skip, limit=limit)
            return [{name}Response.model_validate(e) for e in entities]
            
    def update(self, id: str, dto: {name}Update) -> Optional[{name}Response]:
        with self.uow:
            repo = BaseRepository(self.uow.session, {name}DB)
            entity = repo.get_by_id(id)
            if not entity:
                return None
            for key, value in dto.model_dump(exclude_unset=True).items():
                setattr(entity, key, value)
            repo.update(entity)
            self.uow.commit()
            return {name}Response.model_validate(entity)
            
    def delete(self, id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, {name}DB)
            entity = repo.get_by_id(id)
            if not entity:
                return False
            self.uow.session.delete(entity)
            self.uow.commit()
            return True
"""

API_TEMPLATE = """from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from src.shared.auth.dependencies import require_auth, require_role
from src.shared.unit_of_work import UnitOfWork
from src.domain.{domain_name}.application.schemas import {schemas_imports}
from src.domain.{domain_name}.application.services import {services_imports}

router = APIRouter(prefix="/api/v1/{domain_name}", tags=["{domain_name}"])

def get_uow():
    return UnitOfWork()

{endpoints}
"""

SINGLE_ENDPOINT_TEMPLATE = """
def get_{lower_name}_service(uow: UnitOfWork = Depends(get_uow)) -> {name}Service:
    return {name}Service(uow)

@router.post("/{lower_name}s", response_model={name}Response, status_code=status.HTTP_201_CREATED)
def create_{lower_name}(
    dto: {name}Create, 
    service: {name}Service = Depends(get_{lower_name}_service),
    claims: dict = Depends(require_auth)
):
    return service.create(dto)

@router.get("/{lower_name}s", response_model=List[{name}Response])
def list_{lower_name}s(
    skip: int = 0, limit: int = 100,
    service: {name}Service = Depends(get_{lower_name}_service),
    claims: dict = Depends(require_auth)
):
    return service.list(skip, limit)

@router.get("/{lower_name}s/{{id}}", response_model={name}Response)
def get_{lower_name}(
    id: str,
    service: {name}Service = Depends(get_{lower_name}_service),
    claims: dict = Depends(require_auth)
):
    result = service.get(id)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.patch("/{lower_name}s/{{id}}", response_model={name}Response)
def update_{lower_name}(
    id: str,
    dto: {name}Update,
    service: {name}Service = Depends(get_{lower_name}_service),
    claims: dict = Depends(require_auth)
):
    result = service.update(id, dto)
    if not result:
        raise HTTPException(status_code=404, detail="Not found")
    return result

@router.delete("/{lower_name}s/{{id}}", status_code=status.HTTP_204_NO_CONTENT)
def delete_{lower_name}(
    id: str,
    service: {name}Service = Depends(get_{lower_name}_service),
    claims: dict = Depends(require_auth)
):
    success = service.delete(id)
    if not success:
        raise HTTPException(status_code=404, detail="Not found")
"""

def generate():
    for domain, info in DOMAINS.items():
        path = info["path"]
        os.makedirs(os.path.join(path, "application"), exist_ok=True)
        os.makedirs(os.path.join(path, "presentation"), exist_ok=True)
        
        # Schemas
        schemas_str = "\\n".join([DTO_TEMPLATE.format(name=m) for m in info["models"]])
        with open(os.path.join(path, "application", "schemas.py"), "w") as f:
            f.write(SCHEMA_TEMPLATE.format(schemas=schemas_str))
            
        # Services
        schemas_imports = ", ".join([f"{m}Create, {m}Update, {m}Response" for m in info["models"]])
        if domain == 'admissions':
            model_imports = "ApplicantDB, ApplicantDocumentDB"
        elif domain == 'students':
            model_imports = "StudentDB, GuardianDB, StudentDocumentDB"
        elif domain == 'finance':
            model_imports = "FeeCategoryDB, FeePlanDB, FeePlanItemDB"
        elif domain == 'academic':
            model_imports = "AcademicYearDB, AcademicSessionDB, CampusDB, AcademicClassDB, AcademicSectionDB, SubjectDB"
        else:
            model_imports = ", ".join([f"{m}DB" for m in info["models"]])
        
        services_str = "\\n".join([SINGLE_SERVICE_TEMPLATE.format(name=m) for m in info["models"]])
        with open(os.path.join(path, "application", "services.py"), "w") as f:
            f.write(SERVICE_TEMPLATE.format(
                domain_name=domain if domain != "academic" else "academics",
                schemas_imports=schemas_imports,
                model_imports=model_imports,
                services=services_str
            ))
            
        # API
        services_imports = ", ".join([f"{m}Service" for m in info["models"]])
        endpoints_str = "\\n".join([SINGLE_ENDPOINT_TEMPLATE.format(name=m, lower_name=m.lower()) for m in info["models"]])
        with open(os.path.join(path, "presentation", "api.py"), "w") as f:
            f.write(API_TEMPLATE.format(
                domain_name=domain if domain != "academic" else "academics",
                schemas_imports=schemas_imports,
                services_imports=services_imports,
                endpoints=endpoints_str
            ))
            
if __name__ == "__main__":
    generate()
