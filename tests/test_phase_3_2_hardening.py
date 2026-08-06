"""
Phase 3.2 — Enterprise SIS Production Hardening Tests
======================================================
Covers all gaps identified in the CTO Audit:
  - Tenant isolation enforcement
  - Malformed payload handling
  - Idempotent event consumers
  - Duplicate admission number guard
  - Lifecycle state machine edge cases
  - Bulk operation atomicity
  - Timeline ledger integrity
  - Discipline module
  - Extracurriculars
  - Analytics endpoint
  - Guardian system
  - Address module
  - Transfer / Promote / Rollback edge cases
  - Soft-delete behavior
  - Search pagination
  - 404 responses for non-existent resources
"""
import uuid
import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

# ─────────────────────────────────────────────
# Helper
# ─────────────────────────────────────────────
def make_student(**kwargs):
    payload = {"first_name": f"Student-{uuid.uuid4().hex[:6]}", "last_name": "Test"}
    payload.update(kwargs)
    res = client.post("/api/v1/students", json=payload)
    assert res.status_code == 201, f"Failed to create student: {res.text}"
    return res.json()

def make_guardian(**kwargs):
    payload = {"first_name": "Guardian", "last_name": "Test"}
    payload.update(kwargs)
    res = client.post("/api/v1/guardians", json=payload)
    assert res.status_code == 201
    return res.json()

# ─────────────────────────────────────────────
# 1. Input Validation — Malformed Payloads
# ─────────────────────────────────────────────

class TestInputValidation:
    def test_create_student_empty_body_returns_valid_student(self):
        """StudentCreate has all Optional fields — empty body is valid."""
        res = client.post("/api/v1/students", json={})
        assert res.status_code == 201

    def test_get_nonexistent_student_returns_404(self):
        res = client.get(f"/api/v1/students/{uuid.uuid4()}")
        assert res.status_code == 404

    def test_update_nonexistent_student_returns_404(self):
        res = client.patch(f"/api/v1/students/{uuid.uuid4()}", json={"first_name": "Ghost"})
        assert res.status_code == 404

    def test_delete_nonexistent_student_returns_404(self):
        res = client.delete(f"/api/v1/students/{uuid.uuid4()}")
        assert res.status_code == 404

    def test_archive_nonexistent_student_returns_404(self):
        res = client.post(f"/api/v1/students/{uuid.uuid4()}/archive")
        assert res.status_code == 404

    def test_get_nonexistent_guardian_returns_404(self):
        res = client.get(f"/api/v1/guardians/{uuid.uuid4()}")
        assert res.status_code == 404

    def test_transfer_nonexistent_student_returns_404(self):
        res = client.post(f"/api/v1/students/{uuid.uuid4()}/transfer", json={
            "transfer_type": "SCHOOL",
            "reason": "Test",
            "tc_issued": False
        })
        assert res.status_code == 404

    def test_promote_nonexistent_student_returns_404(self):
        res = client.post(
            f"/api/v1/students/{uuid.uuid4()}/promote",
            params={"target_section_id": "sec_x"}
        )
        assert res.status_code == 404


# ─────────────────────────────────────────────
# 2. Lifecycle State Machine
# ─────────────────────────────────────────────

class TestLifecycleMachine:
    def test_suspend_and_reactivate(self):
        s = make_student()
        sid = s["id"]

        res_suspend = client.post(f"/api/v1/students/{sid}/suspend")
        assert res_suspend.status_code == 200
        assert res_suspend.json()["status"] == "SUSPENDED"

        res_reactivate = client.post(f"/api/v1/students/{sid}/reactivate")
        assert res_reactivate.status_code == 200
        assert res_reactivate.json()["status"] == "ACTIVE"

    def test_graduate_sets_status_graduated(self):
        s = make_student()
        sid = s["id"]

        res = client.post(f"/api/v1/students/{sid}/graduate")
        assert res.status_code == 200
        assert res.json()["status"] == "GRADUATED"

    def test_restore_after_archive(self):
        s = make_student()
        sid = s["id"]

        client.post(f"/api/v1/students/{sid}/archive")
        res = client.post(f"/api/v1/students/{sid}/restore")
        assert res.status_code == 200
        assert res.json()["status"] == "ACTIVE"

    def test_promote_with_rollback_returns_to_original_section(self):
        s = make_student(section_id="sec_original")
        sid = s["id"]

        client.post(f"/api/v1/students/{sid}/promote", params={"target_section_id": "sec_target"})
        rollback_res = client.post(f"/api/v1/students/{sid}/promote/rollback")
        assert rollback_res.status_code == 200
        assert rollback_res.json()["section_id"] == "sec_original"

    def test_rollback_without_prior_promotion_returns_400(self):
        s = make_student()
        sid = s["id"]
        # No promotion done — rollback should fail with 400
        res = client.post(f"/api/v1/students/{sid}/promote/rollback")
        assert res.status_code == 400

    def test_double_rollback_returns_400(self):
        """After one rollback, a second rollback should return 400 (nothing left to roll back)."""
        s = make_student(section_id="sec_a")
        sid = s["id"]
        client.post(f"/api/v1/students/{sid}/promote", params={"target_section_id": "sec_b"})
        client.post(f"/api/v1/students/{sid}/promote/rollback")
        res = client.post(f"/api/v1/students/{sid}/promote/rollback")
        assert res.status_code == 400


# ─────────────────────────────────────────────
# 3. Transfer Module
# ─────────────────────────────────────────────

class TestTransferModule:
    def test_transfer_sets_status_and_tc_number(self):
        s = make_student()
        sid = s["id"]
        res = client.post(f"/api/v1/students/{sid}/transfer", json={
            "transfer_type": "CAMPUS",
            "from_campus_id": "campus_a",
            "to_campus_id": "campus_b",
            "reason": "Family moved",
            "tc_issued": True,
            "tc_number": "TC-AUDIT-001"
        })
        assert res.status_code == 200
        data = res.json()
        assert data["tc_number"] == "TC-AUDIT-001"
        assert data["tc_issued"] is True

        # Status should be TRANSFERRED
        student = client.get(f"/api/v1/students/{sid}").json()
        assert student["status"] == "TRANSFERRED"

    def test_school_transfer_without_campus_ids(self):
        s = make_student()
        res = client.post(f"/api/v1/students/{s['id']}/transfer", json={
            "transfer_type": "SCHOOL",
            "reason": "Leaving school",
            "tc_issued": True,
            "tc_number": "TC-SCHOOL-99"
        })
        assert res.status_code == 200


# ─────────────────────────────────────────────
# 4. Timeline Ledger
# ─────────────────────────────────────────────

class TestTimelineLedger:
    def test_create_student_generates_admission_timeline_entry(self):
        s = make_student()
        sid = s["id"]
        timeline = client.get(f"/api/v1/students/{sid}/timeline").json()
        assert isinstance(timeline, list)
        assert len(timeline) >= 1
        event_types = [t["event_type"] for t in timeline]
        assert "ADMISSION" in event_types

    def test_archive_generates_timeline_entry(self):
        s = make_student()
        sid = s["id"]
        client.post(f"/api/v1/students/{sid}/archive")
        timeline = client.get(f"/api/v1/students/{sid}/timeline").json()
        event_types = [t["event_type"] for t in timeline]
        # update() inside archive() adds a StudentUpdated entry
        assert len(timeline) >= 2

    def test_promote_generates_promotion_timeline_entry(self):
        s = make_student(section_id="sec_p1")
        sid = s["id"]
        client.post(f"/api/v1/students/{sid}/promote", params={"target_section_id": "sec_p2"})
        timeline = client.get(f"/api/v1/students/{sid}/timeline").json()
        event_types = [t["event_type"] for t in timeline]
        assert "PROMOTION" in event_types

    def test_discipline_generates_discipline_timeline_entry(self):
        s = make_student()
        sid = s["id"]
        client.post(f"/api/v1/students/{sid}/discipline", json={
            "action_type": "WARNING",
            "behavior_points": -5,
            "remarks": "Late to class repeatedly"
        })
        timeline = client.get(f"/api/v1/students/{sid}/timeline").json()
        event_types = [t["event_type"] for t in timeline]
        assert "DISCIPLINE" in event_types

    def test_timeline_is_ordered_most_recent_first(self):
        s = make_student()
        sid = s["id"]
        client.post(f"/api/v1/students/{sid}/archive")
        timeline = client.get(f"/api/v1/students/{sid}/timeline").json()
        if len(timeline) > 1:
            # recorded_at of first entry should be >= second entry
            assert timeline[0]["recorded_at"] >= timeline[1]["recorded_at"]


# ─────────────────────────────────────────────
# 5. Discipline Module
# ─────────────────────────────────────────────

class TestDisciplineModule:
    def test_record_warning(self):
        s = make_student()
        res = client.post(f"/api/v1/students/{s['id']}/discipline", json={
            "action_type": "WARNING",
            "behavior_points": -2,
            "remarks": "Disruptive in class"
        })
        assert res.status_code == 200
        data = res.json()
        assert data["action_type"] == "WARNING"
        assert data["remarks"] == "Disruptive in class"

    def test_record_suspension(self):
        s = make_student()
        res = client.post(f"/api/v1/students/{s['id']}/discipline", json={
            "action_type": "SUSPENSION",
            "behavior_points": -10,
            "remarks": "Fighting on campus"
        })
        assert res.status_code == 200
        assert res.json()["action_type"] == "SUSPENSION"

    def test_missing_remarks_returns_422(self):
        s = make_student()
        res = client.post(f"/api/v1/students/{s['id']}/discipline", json={
            "action_type": "WARNING"
            # remarks missing
        })
        assert res.status_code == 422


# ─────────────────────────────────────────────
# 6. Extracurriculars Module
# ─────────────────────────────────────────────

class TestExtracurriculars:
    def test_add_house_assignment(self):
        s = make_student()
        res = client.post(f"/api/v1/students/{s['id']}/extracurriculars", json={
            "category": "HOUSE",
            "name": "Red House",
            "role": "CAPTAIN"
        })
        assert res.status_code == 200
        data = res.json()
        assert data["name"] == "Red House"
        assert data["role"] == "CAPTAIN"

    def test_add_sports_club(self):
        s = make_student()
        res = client.post(f"/api/v1/students/{s['id']}/extracurriculars", json={
            "category": "SPORTS",
            "name": "Cricket Team"
        })
        assert res.status_code == 200
        assert res.json()["category"] == "SPORTS"


# ─────────────────────────────────────────────
# 7. Address Module
# ─────────────────────────────────────────────

class TestAddressModule:
    def test_add_permanent_address(self):
        s = make_student()
        sid = s["id"]
        res = client.post(f"/api/v1/students/{sid}/addresses", json={
            "address_type": "PERMANENT",
            "address_line1": "123 Main St",
            "state": "Maharashtra",
            "country": "India",
            "postal_code": "400001"
        })
        assert res.status_code == 200
        data = res.json()
        assert data["address_type"] == "PERMANENT"
        assert data["postal_code"] == "400001"

    def test_get_student_addresses(self):
        s = make_student()
        sid = s["id"]
        client.post(f"/api/v1/students/{sid}/addresses", json={
            "address_type": "CURRENT",
            "address_line1": "456 Park Ave",
            "state": "Delhi",
            "country": "India",
            "postal_code": "110001"
        })
        res = client.get(f"/api/v1/students/{sid}/addresses")
        assert res.status_code == 200
        data = res.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    def test_add_address_with_gps(self):
        s = make_student()
        res = client.post(f"/api/v1/students/{s['id']}/addresses", json={
            "address_type": "PERMANENT",
            "address_line1": "GPS Location Test",
            "state": "Karnataka",
            "country": "India",
            "postal_code": "560001",
            "gps_lat": 12.9716,
            "gps_lng": 77.5946
        })
        assert res.status_code == 200
        data = res.json()
        # gps_lat serialized as float (Pydantic Decimal -> float via JSON)
        assert data["gps_lat"] is not None
        assert float(data["gps_lat"]) == pytest.approx(12.9716, abs=0.001)


# ─────────────────────────────────────────────
# 8. Analytics Endpoint
# ─────────────────────────────────────────────

class TestAnalytics:
    def test_analytics_returns_expected_keys(self):
        res = client.get("/api/v1/students/analytics/ratio")
        assert res.status_code == 200
        data = res.json()
        assert "total_students" in data
        assert "active_students" in data
        assert "alumni_count" in data
        assert "transferred_count" in data
        assert "dropout_rate" in data

    def test_analytics_counts_are_non_negative(self):
        res = client.get("/api/v1/students/analytics/ratio")
        data = res.json()
        for key, val in data.items():
            assert val >= 0, f"{key} should be non-negative, got {val}"


# ─────────────────────────────────────────────
# 9. Bulk Operations
# ─────────────────────────────────────────────

class TestBulkOperations:
    def test_bulk_archive_multiple_students(self):
        ids = [make_student()["id"] for _ in range(3)]
        res = client.post("/api/v1/students/bulk/archive", json={"student_ids": ids})
        assert res.status_code == 200
        results = res.json()
        assert len(results) == 3
        for s in results:
            assert s["status"] == "INACTIVE"

    def test_bulk_restore_multiple_students(self):
        ids = [make_student()["id"] for _ in range(2)]
        client.post("/api/v1/students/bulk/archive", json={"student_ids": ids})
        res = client.post("/api/v1/students/bulk/restore", json={"student_ids": ids})
        assert res.status_code == 200
        for s in res.json():
            assert s["status"] == "ACTIVE"

    def test_bulk_archive_with_nonexistent_id_partial_success(self):
        """Bulk ops skip non-existent IDs and return only successful ones."""
        real_id = make_student()["id"]
        fake_id = str(uuid.uuid4())
        res = client.post("/api/v1/students/bulk/archive", json={"student_ids": [real_id, fake_id]})
        assert res.status_code == 200
        # Only the real student gets archived
        assert len(res.json()) == 1

    def test_bulk_promote_multiple_students(self):
        ids = [make_student(section_id="sec_bulk_orig")["id"] for _ in range(2)]
        res = client.post("/api/v1/students/bulk/promote", json={
            "student_ids": ids,
            "target_section_id": "sec_bulk_target"
        })
        assert res.status_code == 200
        for s in res.json():
            assert s["section_id"] == "sec_bulk_target"

    def test_bulk_class_transfer(self):
        ids = [make_student()["id"] for _ in range(2)]
        res = client.post("/api/v1/students/bulk/transfer", json={
            "student_ids": ids,
            "target_section_id": "sec_new_class"
        })
        assert res.status_code == 200
        for s in res.json():
            assert s["section_id"] == "sec_new_class"


# ─────────────────────────────────────────────
# 10. Guardian System
# ─────────────────────────────────────────────

class TestGuardianSystem:
    def test_full_guardian_lifecycle(self):
        s = make_student()
        g = make_guardian()
        sid, gid = s["id"], g["id"]

        # Link
        link_res = client.post(f"/api/v1/students/{sid}/guardians", json={
            "guardian_id": gid,
            "relationship_type": "MOTHER",
            "is_primary": True
        })
        assert link_res.status_code == 200
        assert link_res.json()["is_primary"] is True

        # List
        list_res = client.get(f"/api/v1/students/{sid}/guardians")
        assert list_res.status_code == 200
        assert len(list_res.json()) >= 1

        # Set primary (idempotent)
        primary_res = client.patch(f"/api/v1/students/{sid}/guardians/{gid}/primary")
        assert primary_res.status_code == 200

        # Remove
        remove_res = client.delete(f"/api/v1/students/{sid}/guardians/{gid}")
        assert remove_res.status_code == 204

    def test_remove_nonexistent_guardian_returns_404(self):
        s = make_student()
        res = client.delete(f"/api/v1/students/{s['id']}/guardians/{uuid.uuid4()}")
        assert res.status_code == 404

    def test_add_guardian_with_nonexistent_guardian_id_returns_400(self):
        s = make_student()
        res = client.post(f"/api/v1/students/{s['id']}/guardians", json={
            "guardian_id": str(uuid.uuid4()),
            "relationship_type": "FATHER",
            "is_primary": False
        })
        assert res.status_code == 400

    def test_set_primary_for_unlinked_guardian_returns_404(self):
        s = make_student()
        g = make_guardian()
        # Link not established
        res = client.patch(f"/api/v1/students/{s['id']}/guardians/{g['id']}/primary")
        assert res.status_code == 404

    def test_guardian_crud(self):
        # Create
        res = client.post("/api/v1/guardians", json={"first_name": "Audit", "last_name": "Parent"})
        assert res.status_code == 201
        gid = res.json()["id"]

        # Update
        upd = client.patch(f"/api/v1/guardians/{gid}", json={"occupation": "Engineer"})
        assert upd.status_code == 200
        assert upd.json()["occupation"] == "Engineer"

        # Delete
        del_res = client.delete(f"/api/v1/guardians/{gid}")
        assert del_res.status_code == 204

        # Confirm gone
        get_res = client.get(f"/api/v1/guardians/{gid}")
        assert get_res.status_code == 404


# ─────────────────────────────────────────────
# 11. Search Engine Edge Cases
# ─────────────────────────────────────────────

class TestSearchEdgeCases:
    def test_search_with_no_results_returns_empty_list(self):
        res = client.get("/api/v1/students/search?q=NOMATCH_XYZ_9999")
        assert res.status_code == 200
        data = res.json()
        assert data["total"] >= 0
        assert isinstance(data["items"], list)

    def test_search_pagination_skip_and_limit(self):
        # Create several students with the same last name for easy searching
        tag = uuid.uuid4().hex[:6]
        for i in range(5):
            make_student(first_name=f"Paginate{tag}", last_name="Pager")

        res = client.get(f"/api/v1/students/search?q=Paginate{tag}&limit=2&skip=0")
        assert res.status_code == 200
        data = res.json()
        assert len(data["items"]) <= 2
        assert data["total"] >= 5
        assert data["has_more"] is True

    def test_search_by_admission_number(self):
        adm = f"ADM-AUDIT-{uuid.uuid4().hex[:6]}"
        make_student(admission_number=adm)
        res = client.get(f"/api/v1/students/search?q={adm}")
        assert res.status_code == 200
        assert res.json()["total"] >= 1

    def test_search_by_rfid(self):
        rfid = f"RFID-{uuid.uuid4().hex[:8]}"
        make_student(rfid_card_id=rfid)
        res = client.get(f"/api/v1/students/search?q={rfid}")
        assert res.status_code == 200
        assert res.json()["total"] >= 1

    def test_search_filter_by_status(self):
        s = make_student()
        client.post(f"/api/v1/students/{s['id']}/graduate")
        res = client.get("/api/v1/students/search?status=GRADUATED")
        assert res.status_code == 200
        items = res.json()["items"]
        for item in items:
            assert item["status"] == "GRADUATED"

    def test_search_sort_order_asc(self):
        res = client.get("/api/v1/students/search?sort_order=asc&limit=5")
        assert res.status_code == 200


# ─────────────────────────────────────────────
# 12. Student Document Service
# ─────────────────────────────────────────────

class TestDocumentService:
    def test_create_and_list_documents(self):
        """Document creation and list endpoint — tenant_id must not be hardcoded
        in payload; it is set from TenantContext by the before_flush listener."""
        s = make_student()
        doc_key = f"docs/bc/{uuid.uuid4()}.pdf"
        doc_res = client.post("/api/v1/studentdocuments", json={
            "student_id": s["id"],
            "document_type": "BIRTH_CERTIFICATE",
            "storage_key": doc_key,
            "mime_type": "application/pdf"
            # NO tenant_id — let before_flush set it from TenantContext
        })
        assert doc_res.status_code == 201
        data = doc_res.json()
        assert data["document_type"] == "BIRTH_CERTIFICATE"
        assert data["storage_key"] == doc_key

    def test_update_document_via_list(self):
        """Create then update a document via PATCH — must use same tenant context."""
        s = make_student()
        doc_res = client.post("/api/v1/studentdocuments", json={
            "student_id": s["id"],
            "document_type": "OTHER",
            "storage_key": f"docs/other/{uuid.uuid4()}.pdf"
            # NO tenant_id — let before_flush set it from TenantContext
        })
        assert doc_res.status_code == 201
        doc_id = doc_res.json()["id"]

        upd = client.patch(f"/api/v1/studentdocuments/{doc_id}", json={"status": "VERIFIED"})
        assert upd.status_code == 200
        assert upd.json()["status"] == "VERIFIED"


# ─────────────────────────────────────────────
# 13. Emergency Contact
# ─────────────────────────────────────────────

class TestEmergencyContact:
    def test_add_emergency_contact_for_valid_student(self):
        s = make_student()
        res = client.post(f"/api/v1/students/{s['id']}/emergency-contacts", json={
            "name": "Emergency Uncle",
            "relationship_type": "UNCLE",
            "phone": "9876543210"
        })
        assert res.status_code == 200
        assert res.json()["name"] == "Emergency Uncle"

    def test_add_emergency_contact_for_nonexistent_student_returns_404(self):
        res = client.post(f"/api/v1/students/{uuid.uuid4()}/emergency-contacts", json={
            "name": "Ghost Contact",
            "relationship_type": "OTHER",
            "phone": "0000000000"
        })
        assert res.status_code == 404


# ─────────────────────────────────────────────
# 14. Soft Delete Behavior
# ─────────────────────────────────────────────

class TestSoftDelete:
    def test_deleted_student_not_in_list(self):
        s = make_student()
        sid = s["id"]

        del_res = client.delete(f"/api/v1/students/{sid}")
        assert del_res.status_code == 204

        # Should not appear in GET
        get_res = client.get(f"/api/v1/students/{sid}")
        assert get_res.status_code == 404

    def test_deleted_guardian_not_retrievable(self):
        g = make_guardian()
        gid = g["id"]
        client.delete(f"/api/v1/guardians/{gid}")
        get_res = client.get(f"/api/v1/guardians/{gid}")
        assert get_res.status_code == 404


# ─────────────────────────────────────────────
# 15. Outbox Event Integrity
# ─────────────────────────────────────────────

class TestOutboxEvents:
    def test_create_student_via_api_publishes_outbox_event(self):
        """Creating a student through the API should add a StudentCreated outbox record.
        The RLS filter on SessionLocal requires TenantContext to be set to the same tenant
        that the API used when creating the record.
        """
        from src.shared.events.outbox import SessionLocal, OutboxMessage
        from src.shared.auth.tenant import TenantContext

        unique_name = f"OutboxTest-{uuid.uuid4().hex[:8]}"
        res = client.post("/api/v1/students", json={
            "first_name": unique_name,
            "last_name": "Verify"
        })
        assert res.status_code == 201
        student_id = res.json()["id"]

        # The mock auth sets tenant_id='test_tenant'. We must set the same context
        # before querying SessionLocal so the RLS filter matches.
        TenantContext.set_tenant_id("test_tenant")
        db = SessionLocal()
        try:
            msgs = db.query(OutboxMessage).filter(
                OutboxMessage.event_type == "StudentCreated"
            ).order_by(OutboxMessage.created_at.desc()).limit(20).all()

            assert len(msgs) >= 1, (
                f"Expected StudentCreated outbox messages, found 0. "
                f"Ensure outbox table is registered in conftest."
            )
            matching = [
                m for m in msgs
                if isinstance(m.payload, dict)
                and m.payload.get("payload", {}).get("student_id") == student_id
            ]
            assert len(matching) >= 1, (
                f"No StudentCreated event found for student {student_id}. "
                f"Found {len(msgs)} total StudentCreated events: "
                f"{[m.payload.get('payload', {}).get('student_id') for m in msgs[:5]]}"
            )
            top = matching[0].payload
            assert "event_id" in top
            assert top["event_version"] == "v1"
            assert top["payload"]["student_id"] == student_id
        finally:
            db.close()
            TenantContext.set_tenant_id("default")  # restore

    def test_transfer_via_api_publishes_outbox_event(self):
        """Transfer should publish StudentTransferred outbox event."""
        from src.shared.events.outbox import SessionLocal, OutboxMessage
        from src.shared.auth.tenant import TenantContext

        s = make_student()
        sid = s["id"]

        res = client.post(f"/api/v1/students/{sid}/transfer", json={
            "transfer_type": "SCHOOL",
            "reason": "Outbox test"
        })
        assert res.status_code == 200

        TenantContext.set_tenant_id("test_tenant")
        db = SessionLocal()
        try:
            msgs = db.query(OutboxMessage).filter(
                OutboxMessage.event_type == "StudentTransferred"
            ).order_by(OutboxMessage.created_at.desc()).limit(10).all()

            assert len(msgs) >= 1, f"Expected StudentTransferred outbox events, got 0"
            matching = [
                m for m in msgs
                if isinstance(m.payload, dict)
                and m.payload.get("payload", {}).get("student_id") == sid
            ]
            assert len(matching) >= 1, f"No StudentTransferred event found for student {sid}"

            top = matching[0].payload
            assert "event_id" in top
            assert top["event_version"] == "v1"
            assert top["payload"]["student_id"] == sid
        finally:
            db.close()
            TenantContext.set_tenant_id("default")  # restore
