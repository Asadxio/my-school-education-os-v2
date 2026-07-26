import uuid
from typing import Optional
from datetime import datetime
from src.shared.unit_of_work import UnitOfWork
from src.shared.repository import BaseRepository
from src.shared.storage.provider import StorageProvider
from src.domain.documents.infrastructure.models import DocumentDB
from src.domain.documents.application.schemas import DocumentResponse, DocumentPreviewResponse

class DocumentService:
    def __init__(self, uow: UnitOfWork, storage: StorageProvider):
        self.uow = uow
        self.storage = storage

    def upload_document(self, tenant_id: str, file_data: bytes, file_name: str, mime_type: str) -> DocumentResponse:
        if not self.storage.validate_file(file_data, mime_type):
            raise ValueError("Invalid file size or type")

        file_key = self.storage.upload(file_data, file_name, mime_type)
        metadata = self.storage.get_metadata(file_key)
        
        with self.uow:
            repo = BaseRepository(self.uow.session, DocumentDB)
            entity = DocumentDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                file_key=file_key,
                file_name=file_name,
                mime_type=mime_type,
                size_bytes=metadata.get("size", len(file_data)),
                verification_status="pending",
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            repo.add(entity)
            self.uow.commit()
            return DocumentResponse.model_validate(entity)

    def replace_document(self, document_id: str, file_data: bytes, file_name: str, mime_type: str) -> Optional[DocumentResponse]:
        if not self.storage.validate_file(file_data, mime_type):
            raise ValueError("Invalid file size or type")

        with self.uow:
            repo = BaseRepository(self.uow.session, DocumentDB)
            entity = repo.get_by_id(document_id)
            if not entity:
                return None
            
            # delete old file
            self.storage.delete(entity.file_key)
            
            # upload new
            new_file_key = self.storage.upload(file_data, file_name, mime_type)
            metadata = self.storage.get_metadata(new_file_key)
            
            entity.file_key = new_file_key
            entity.file_name = file_name
            entity.mime_type = mime_type
            entity.size_bytes = metadata.get("size", len(file_data))
            entity.verification_status = "pending"
            entity.updated_at = datetime.utcnow()
            
            repo.update(entity)
            self.uow.commit()
            return DocumentResponse.model_validate(entity)

    def delete_document(self, document_id: str) -> bool:
        with self.uow:
            repo = BaseRepository(self.uow.session, DocumentDB)
            entity = repo.get_by_id(document_id)
            if not entity:
                return False
                
            self.storage.delete(entity.file_key)
            self.uow.session.delete(entity)
            self.uow.commit()
            return True

    def get_metadata(self, document_id: str) -> Optional[DocumentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, DocumentDB)
            entity = repo.get_by_id(document_id)
            if not entity:
                return None
            return DocumentResponse.model_validate(entity)

    def update_verification_status(self, document_id: str, status: str) -> Optional[DocumentResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, DocumentDB)
            entity = repo.get_by_id(document_id)
            if not entity:
                return None
                
            entity.verification_status = status
            entity.updated_at = datetime.utcnow()
            repo.update(entity)
            self.uow.commit()
            return DocumentResponse.model_validate(entity)

    def get_preview(self, document_id: str) -> Optional[DocumentPreviewResponse]:
        with self.uow:
            repo = BaseRepository(self.uow.session, DocumentDB)
            entity = repo.get_by_id(document_id)
            if not entity:
                return None
            
            preview_url = self.storage.generate_preview(entity.file_key)
            return DocumentPreviewResponse(url=preview_url)
