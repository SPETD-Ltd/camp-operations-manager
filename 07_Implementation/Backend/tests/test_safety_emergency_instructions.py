import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import delete, select, text
from sqlalchemy.exc import DBAPIError

pytest_plugins = ("test_api",)

from test_api import client
from app.database import SessionLocal
from app.models import SafetyEmergencyInstruction, SafetyEmergencyInstructionEvent


def test_safety_emergency_instructions_preserve_issue_delivery_acknowledgement_and_cancellation(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    now = datetime.now(timezone.utc).replace(microsecond=0)
    base = f"/api/v1/companies/{company_id}/safety/emergency-instructions"

    naive = client.post(base, json={
        "emergency_type": "tsunami",
        "issuing_authority": "Camp management",
        "affected_scope_type": "camp",
        "affected_scope_description": "Camp 1, recorded scope only",
        "immediate_instructions": "Move away from the shoreline towards higher ground.",
        "intended_recipients": "All personnel recorded as present at Camp 1.",
        "issued_at": now.replace(tzinfo=None).isoformat(),
    }, headers=api_context["headers"])
    assert naive.status_code == 422

    issued = client.post(base, json={
        "emergency_type": "tsunami",
        "issuing_authority": "Authorised duty manager",
        "affected_scope_type": "camp",
        "affected_scope_description": "Camp 1, recorded scope only",
        "immediate_instructions": "Move away from the shoreline towards higher ground.",
        "intended_recipients": "All personnel recorded as present at Camp 1.",
        "issued_at": now.isoformat(),
    }, headers=api_context["headers"])
    assert issued.status_code == 201, issued.text
    instruction = issued.json()
    instruction_id = uuid.UUID(instruction["id"])
    assert instruction["status"] == "active"
    assert instruction["issued_by_user_id"] == api_context["user_id"]

    endpoint = f"{base}/{instruction_id}/events"
    invalid_delivery = client.post(endpoint, json={
        "event_type": "delivery_recorded",
        "event_at": (now + timedelta(minutes=1)).isoformat(),
        "event_details": "Delivery result missing recipient and status.",
    }, headers=api_context["headers"])
    assert invalid_delivery.status_code == 422

    updated = client.post(endpoint, json={
        "event_type": "instruction_updated",
        "event_at": (now + timedelta(minutes=1)).isoformat(),
        "revised_instructions": "Updated instruction: continue inland and follow the authorised assembly direction.",
        "event_details": "Instruction wording updated by the duty manager.",
        "evidence_reference": "RADIO-LOG-001",
    }, headers=api_context["headers"])
    assert updated.status_code == 201, updated.text

    delivery = client.post(endpoint, json={
        "event_type": "delivery_recorded",
        "event_at": (now + timedelta(minutes=2)).isoformat(),
        "recipient_reference": "Camp 1 radio operator",
        "delivery_status": "unable_to_confirm",
        "event_details": "Radio transmission attempted; receipt could not be confirmed.",
    }, headers=api_context["headers"])
    assert delivery.status_code == 201, delivery.text

    delivery_confirmed = client.post(endpoint, json={
        "event_type": "delivery_recorded",
        "event_at": (now + timedelta(minutes=2, seconds=30)).isoformat(),
        "recipient_reference": "Camp 1 team leader",
        "delivery_status": "delivered",
        "event_details": "Team leader confirmed receipt of the instruction by radio.",
        "evidence_reference": "RADIO-DELIVERY-003",
    }, headers=api_context["headers"])
    assert delivery_confirmed.status_code == 201, delivery_confirmed.text

    acknowledgement = client.post(endpoint, json={
        "event_type": "acknowledgement_recorded",
        "event_at": (now + timedelta(minutes=3)).isoformat(),
        "recipient_reference": "Camp 1 team leader",
        "acknowledgement_status": "acknowledged",
        "event_details": "Team leader confirmed receipt by radio.",
        "evidence_reference": "RADIO-ACK-002",
    }, headers=api_context["headers"])
    assert acknowledgement.status_code == 201, acknowledgement.text

    action = client.post(endpoint, json={
        "event_type": "action_recorded",
        "event_at": (now + timedelta(minutes=4)).isoformat(),
        "event_details": "Personnel accountability check commenced at the recorded assembly location.",
    }, headers=api_context["headers"])
    assert action.status_code == 201, action.text

    out_of_order = client.post(endpoint, json={
        "event_type": "action_recorded",
        "event_at": (now + timedelta(minutes=2, seconds=45)).isoformat(),
        "event_details": "Out-of-order event must be rejected.",
    }, headers=api_context["headers"])
    assert out_of_order.status_code == 422

    cancelled = client.post(endpoint, json={
        "event_type": "cancelled",
        "event_at": (now + timedelta(minutes=5)).isoformat(),
        "event_details": "Instruction cancelled by the issuing authority; replacement instructions are recorded separately if issued.",
    }, headers=api_context["headers"])
    assert cancelled.status_code == 201, cancelled.text

    after_cancel = client.post(endpoint, json={
        "event_type": "action_recorded",
        "event_at": (now + timedelta(minutes=6)).isoformat(),
        "event_details": "No further events may be added after cancellation.",
    }, headers=api_context["headers"])
    assert after_cancel.status_code == 409

    listed = client.get(f"{base}/{instruction_id}/events", headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert [event["event_type"] for event in listed.json()] == [
        "instruction_updated", "delivery_recorded", "delivery_recorded", "acknowledgement_recorded", "action_recorded", "cancelled",
    ]
    assert listed.json()[1]["delivery_status"] == "unable_to_confirm"
    assert listed.json()[2]["delivery_status"] == "delivered"
    assert listed.json()[3]["acknowledgement_status"] == "acknowledged"

    with SessionLocal() as db:
        persisted = db.scalar(select(SafetyEmergencyInstruction).where(
            SafetyEmergencyInstruction.id == instruction_id,
            SafetyEmergencyInstruction.company_id == company_id,
        ))
        assert persisted is not None
        assert persisted.status == "cancelled"
        event_id = uuid.UUID(listed.json()[0]["id"])
        with pytest.raises(DBAPIError):
            db.execute(
                text("UPDATE safety_emergency_instruction_events SET event_details = 'rewritten' WHERE id = :id"),
                {"id": event_id},
            )
            db.flush()
        db.rollback()

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_emergency_instruction_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyEmergencyInstructionEvent).where(
            SafetyEmergencyInstructionEvent.company_id == company_id,
            SafetyEmergencyInstructionEvent.instruction_id == instruction_id,
        ))
        db.execute(text("ALTER TABLE safety_emergency_instruction_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyEmergencyInstruction).where(
            SafetyEmergencyInstruction.company_id == company_id,
            SafetyEmergencyInstruction.id == instruction_id,
        ))
        db.commit()
