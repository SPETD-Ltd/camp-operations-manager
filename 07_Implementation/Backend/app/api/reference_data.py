from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models.reference_data import (
    ReferenceDataCategory,
    ReferenceDataItem,
    ReferenceDataItemVersion,
)
from app.schemas.reference_data import (
    ReferenceCategoryActiveUpdate,
    ReferenceCategoryCreate,
    ReferenceCategoryRead,
    ReferenceItemCreate,
    ReferenceItemRead,
    ReferenceItemVersionCreate,
    ReferenceItemVersionRead,
)
from app.security import CurrentAuth, get_current_auth
from app.request_context import get_client_ip
from app.services.audit import record_audit_event
from app.services.sync_events import record_reference_data_sync_event


router = APIRouter(prefix="/companies/{company_id}/reference-data", tags=["Reference Data"])


def _audit(db, auth, request, company_id, action, entity_type, entity_id, details):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


def _get_category(db, company_id, category_id, *, lock=False):
    statement = select(ReferenceDataCategory).where(
        ReferenceDataCategory.id == category_id,
        ReferenceDataCategory.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()
    category = db.scalar(statement)
    if category is None:
        raise HTTPException(status_code=404, detail="Reference category not found.")
    return category


def _get_item(db, company_id, item_id, *, lock=False):
    statement = select(ReferenceDataItem).where(
        ReferenceDataItem.id == item_id,
        ReferenceDataItem.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()
    item = db.scalar(statement)
    if item is None:
        raise HTTPException(status_code=404, detail="Reference item not found.")
    return item


def _version_as_of(db, company_id, category_id, item_id, as_of_date):
    return db.scalar(
        select(ReferenceDataItemVersion).where(
            ReferenceDataItemVersion.company_id == company_id,
            ReferenceDataItemVersion.category_id == category_id,
            ReferenceDataItemVersion.item_id == item_id,
            ReferenceDataItemVersion.effective_from <= as_of_date,
        ).order_by(
            ReferenceDataItemVersion.effective_from.desc(),
            ReferenceDataItemVersion.version_number.desc(),
        ).limit(1)
    )


def _validate_parent(db, category, item_id, parent_item_id, effective_from):
    if parent_item_id is None:
        return
    if not category.is_hierarchical:
        raise HTTPException(
            status_code=422,
            detail="This reference category does not allow hierarchical values.",
        )

    seen = set()
    current_id = parent_item_id
    while current_id is not None:
        if current_id == item_id:
            raise HTTPException(
                status_code=422,
                detail="A reference value cannot become its own ancestor.",
            )
        if current_id in seen:
            raise HTTPException(
                status_code=409,
                detail="The existing reference hierarchy contains a cycle.",
            )
        seen.add(current_id)
        parent = _get_item(db, category.company_id, current_id)
        if parent.category_id != category.id:
            raise HTTPException(
                status_code=422,
                detail="A parent reference value must belong to the same category.",
            )
        parent_version = _version_as_of(
            db, category.company_id, category.id, current_id, effective_from
        )
        if parent_version is None or not parent_version.is_active:
            raise HTTPException(
                status_code=422,
                detail="The selected parent must be active on the effective date.",
            )
        current_id = parent_version.parent_item_id


def _validate_no_active_children(db, category, item_id, effective_from):
    child_ids = db.scalars(
        select(ReferenceDataItem.id).where(
            ReferenceDataItem.company_id == category.company_id,
            ReferenceDataItem.category_id == category.id,
        )
    ).all()
    for child_id in child_ids:
        child_version = _version_as_of(
            db, category.company_id, category.id, child_id, effective_from
        )
        if (
            child_version is not None
            and child_version.is_active
            and child_version.parent_item_id == item_id
        ):
            raise HTTPException(
                status_code=409,
                detail="An active parent value cannot be retired while active child values remain beneath it.",
            )


@router.get("/categories", response_model=list[ReferenceCategoryRead])
def list_categories(
    company_id: UUID,
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "reference_data.read")
    statement = select(ReferenceDataCategory).where(
        ReferenceDataCategory.company_id == company_id
    )
    if not include_inactive:
        statement = statement.where(ReferenceDataCategory.is_active.is_(True))
    return db.scalars(
        statement.order_by(ReferenceDataCategory.code, ReferenceDataCategory.id)
    ).all()


@router.post("/categories", response_model=ReferenceCategoryRead, status_code=201)
def create_category(
    company_id: UUID,
    payload: ReferenceCategoryCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "reference_data.manage")
    category = ReferenceDataCategory(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        **payload.model_dump(),
    )
    db.add(category)
    try:
        db.flush()
        record_reference_data_sync_event(
            db,
            record=category,
            entity_type="reference_category",
            actor_user_id=auth.user.id,
        )
        _audit(
            db, auth, request, company_id,
            "reference_data.category_created", "reference_data_category",
            category.id,
            {"code": category.code, "owner_module": category.owner_module},
        )
        db.commit()
        db.refresh(category)
        return category
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A reference category with this code already exists.",
        )
    except Exception:
        db.rollback()
        raise


@router.patch(
    "/categories/{category_id}/active",
    response_model=ReferenceCategoryRead,
)
def set_category_active(
    company_id: UUID,
    category_id: UUID,
    payload: ReferenceCategoryActiveUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "reference_data.manage")
    category = _get_category(db, company_id, category_id, lock=True)
    if category.is_active == payload.is_active:
        return category
    category.is_active = payload.is_active
    try:
        db.flush()
        record_reference_data_sync_event(
            db,
            record=category,
            entity_type="reference_category",
            actor_user_id=auth.user.id,
            operation_type="update",
        )
        _audit(
            db, auth, request, company_id,
            "reference_data.category_active_changed",
            "reference_data_category", category.id,
            {"is_active": payload.is_active},
        )
        db.commit()
        db.refresh(category)
        return category
    except Exception:
        db.rollback()
        raise


@router.get(
    "/categories/{category_id}/items",
    response_model=list[ReferenceItemRead],
)
def list_items(
    company_id: UUID,
    category_id: UUID,
    as_of_date: date = Query(default_factory=date.today),
    include_inactive: bool = False,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "reference_data.read")
    category = _get_category(db, company_id, category_id)
    if not category.is_active and not include_inactive:
        raise HTTPException(status_code=404, detail="Reference category not found.")

    items = db.scalars(
        select(ReferenceDataItem).where(
            ReferenceDataItem.company_id == company_id,
            ReferenceDataItem.category_id == category_id,
        ).order_by(ReferenceDataItem.code, ReferenceDataItem.id)
        .offset(offset).limit(limit)
    ).all()

    results = []
    for item in items:
        version = _version_as_of(
            db, company_id, category_id, item.id, as_of_date
        )
        if version is None:
            continue
        if not include_inactive and not version.is_active:
            continue
        results.append({
            "id": item.id,
            "company_id": item.company_id,
            "category_id": item.category_id,
            "code": item.code,
            "created_by_user_id": item.created_by_user_id,
            "created_at": item.created_at,
            "current_version": version,
        })
    return results


@router.post(
    "/categories/{category_id}/items",
    response_model=ReferenceItemRead,
    status_code=201,
)
def create_item(
    company_id: UUID,
    category_id: UUID,
    payload: ReferenceItemCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "reference_data.manage")
    category = _get_category(db, company_id, category_id, lock=True)
    if not category.is_active:
        raise HTTPException(status_code=409, detail="Inactive categories cannot receive new values.")
    if not category.allow_custom_values:
        raise HTTPException(status_code=403, detail="This category does not allow custom values.")
    _validate_parent(
        db, category, None, payload.parent_item_id, payload.effective_from
    )

    item = ReferenceDataItem(
        company_id=company_id,
        category_id=category_id,
        code=payload.code,
        created_by_user_id=auth.user.id,
    )
    db.add(item)
    try:
        db.flush()
        version = ReferenceDataItemVersion(
            company_id=company_id,
            category_id=category_id,
            item_id=item.id,
            version_number=1,
            display_name=payload.display_name,
            description=payload.description,
            parent_item_id=payload.parent_item_id,
            effective_from=payload.effective_from,
            is_active=True,
            change_reason=payload.change_reason,
            created_by_user_id=auth.user.id,
        )
        db.add(version)
        db.flush()
        record_reference_data_sync_event(
            db,
            record=item,
            entity_type="reference_item",
            actor_user_id=auth.user.id,
        )
        record_reference_data_sync_event(
            db,
            record=version,
            entity_type="reference_item_version",
            actor_user_id=auth.user.id,
        )
        _audit(
            db, auth, request, company_id,
            "reference_data.item_created", "reference_data_item", item.id,
            {
                "category_id": str(category_id),
                "code": item.code,
                "version": 1,
                "effective_from": payload.effective_from.isoformat(),
            },
        )
        db.commit()
        db.refresh(item)
        db.refresh(version)
        return {
            "id": item.id,
            "company_id": item.company_id,
            "category_id": item.category_id,
            "code": item.code,
            "created_by_user_id": item.created_by_user_id,
            "created_at": item.created_at,
            "current_version": version,
        }
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A reference value with this code already exists in this category.",
        )
    except Exception:
        db.rollback()
        raise


@router.post(
    "/items/{item_id}/versions",
    response_model=ReferenceItemVersionRead,
    status_code=201,
)
def create_item_version(
    company_id: UUID,
    item_id: UUID,
    payload: ReferenceItemVersionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "reference_data.manage")
    item = _get_item(db, company_id, item_id, lock=True)
    category = _get_category(db, company_id, item.category_id, lock=True)
    if not category.is_active:
        raise HTTPException(status_code=409, detail="Inactive categories cannot be changed.")

    latest = db.scalar(
        select(ReferenceDataItemVersion).where(
            ReferenceDataItemVersion.company_id == company_id,
            ReferenceDataItemVersion.category_id == item.category_id,
            ReferenceDataItemVersion.item_id == item.id,
        ).order_by(
            ReferenceDataItemVersion.effective_from.desc(),
            ReferenceDataItemVersion.version_number.desc(),
        ).limit(1).with_for_update()
    )
    if latest is None:
        raise HTTPException(status_code=409, detail="Reference item has no initial version.")
    if payload.effective_from <= latest.effective_from:
        raise HTTPException(
            status_code=422,
            detail="A new version must have an effective date later than the previous version.",
        )
    changes = payload.model_dump(exclude_unset=True)
    display_name = changes.get("display_name", latest.display_name)
    description = changes.get("description", latest.description)
    parent_item_id = changes.get("parent_item_id", latest.parent_item_id)
    is_active = changes.get("is_active", latest.is_active)

    if (
        display_name == latest.display_name
        and description == latest.description
        and parent_item_id == latest.parent_item_id
        and is_active == latest.is_active
    ):
        raise HTTPException(
            status_code=422,
            detail="A new version must change at least one effective reference value attribute.",
        )

    if latest.is_active and not is_active:
        _validate_no_active_children(
            db, category, item.id, payload.effective_from
        )
    _validate_parent(
        db, category, item.id, parent_item_id, payload.effective_from
    )

    version = ReferenceDataItemVersion(
        company_id=company_id,
        category_id=item.category_id,
        item_id=item.id,
        version_number=latest.version_number + 1,
        display_name=display_name,
        description=description,
        parent_item_id=parent_item_id,
        effective_from=payload.effective_from,
        is_active=is_active,
        change_reason=payload.change_reason,
        created_by_user_id=auth.user.id,
    )
    db.add(version)
    try:
        db.flush()
        record_reference_data_sync_event(
            db,
            record=version,
            entity_type="reference_item_version",
            actor_user_id=auth.user.id,
        )
        _audit(
            db, auth, request, company_id,
            "reference_data.item_version_created",
            "reference_data_item", item.id,
            {
                "version": version.version_number,
                "effective_from": version.effective_from.isoformat(),
                "is_active": version.is_active,
                "change_reason": version.change_reason,
            },
        )
        db.commit()
        db.refresh(version)
        return version
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A reference item version conflicts with an existing version.",
        )
    except Exception:
        db.rollback()
        raise


@router.get(
    "/items/{item_id}/history",
    response_model=list[ReferenceItemVersionRead],
)
def list_item_history(
    company_id: UUID,
    item_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "reference_data.read")
    item = _get_item(db, company_id, item_id)
    return db.scalars(
        select(ReferenceDataItemVersion).where(
            ReferenceDataItemVersion.company_id == company_id,
            ReferenceDataItemVersion.category_id == item.category_id,
            ReferenceDataItemVersion.item_id == item.id,
        ).order_by(
            ReferenceDataItemVersion.version_number,
        )
    ).all()
