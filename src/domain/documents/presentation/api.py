from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from src.shared.auth.dependencies import require_auth
from src.shared.unit_of_work import UnitOfWork
from src.shared.storage.local import LocalStorageProvider
from src.domain.documents.application.services import DocumentService
from src.domain.documents.application.schemas import DocumentResponse, DocumentPreviewResponse, DocumentMetadataUpdate

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])

def get_uow():
    return UnitOfWork()

def get_storage():
    return LocalStorageProvider()

def get_document_service(uow: UnitOfWork = Depends(get_uow), storage: LocalStorageProvider = Depends(get_storage)) -> DocumentService:
    return DocumentService(uow, storage)

@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    service: DocumentService = Depends(get_document_service),
    claims: dict = Depends(require_auth)
):
    tenant_id = claims.get("tenant_id", "default")
    content = await file.read()
    try:
        return service.upload_document(tenant_id, content, file.filename, file.content_type)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{id}/replace", response_model=DocumentResponse)
async def replace_document(
    id: str,
    file: UploadFile = File(...),
    service: DocumentService = Depends(get_document_service),
    claims: dict = Depends(require_auth)
):
    content = await file.read()
    try:
        result = service.replace_document(id, content, file.filename, file.content_type)
        if not result:
            raise HTTPException(status_code=404, detail="Document not found")
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    id: str,
    service: DocumentService = Depends(get_document_service),
    claims: dict = Depends(require_auth)
):
    success = service.delete_document(id)
    if not success:
        raise HTTPException(status_code=404, detail="Document not found")

@router.get("/{id}/metadata", response_model=DocumentResponse)
def get_metadata(
    id: str,
    service: DocumentService = Depends(get_document_service),
    claims: dict = Depends(require_auth)
):
    result = service.get_metadata(id)
    if not result:
        raise HTTPException(status_code=404, detail="Document not found")
    return result

@router.patch("/{id}/verification", response_model=DocumentResponse)
def update_verification_status(
    id: str,
    dto: DocumentMetadataUpdate,
    service: DocumentService = Depends(get_document_service),
    claims: dict = Depends(require_auth)
):
    result = service.update_verification_status(id, dto.verification_status)
    if not result:
        raise HTTPException(status_code=404, detail="Document not found")
    return result

@router.get("/{id}/preview", response_model=DocumentPreviewResponse)
def get_preview(
    id: str,
    service: DocumentService = Depends(get_document_service),
    claims: dict = Depends(require_auth)
):
    result = service.get_preview(id)
    if not result:
        raise HTTPException(status_code=404, detail="Document not found")
    return result
