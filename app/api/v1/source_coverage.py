
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy.orm import Session

from app.api.dependencies import (
    require_driver_access,
    require_roles,
)
from app.db.database import get_db
from app.models.driver import Driver
from app.schemas.source_coverage import (
    SourceCoverageCreate,
    SourceCoverageResponse,
    SourceCoverageListResponse,
)
from app.services.source_coverage_service import (
    create_source_coverage,
    list_source_coverage,
    get_source_coverage,
)

router = APIRouter(
    prefix="/hos/coverage",
    tags=["Source Coverage"],
)


@router.post(
    "/{driver_id}",
    response_model=SourceCoverageResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(
            require_roles(
                "ADMIN",
                "COMPLIANCE_MANAGER",
            )
        )
    ],
)
def create_coverage(
    driver_id: int,
    payload: SourceCoverageCreate,
    db: Session = Depends(get_db),
):
    return create_source_coverage(
        db=db,
        driver_id=driver_id,
        payload=payload,
    )


@router.get(
    "/{driver_id}",
    response_model=SourceCoverageListResponse,
    dependencies=[
        Depends(
            require_driver_access(
                "ADMIN",
                "COMPLIANCE_MANAGER",
                "AUDITOR",
                "VIEWER",
            )
        )
    ],
)
def get_driver_coverage(
    driver_id: int,
    db: Session = Depends(get_db),
):
    driver = db.query(Driver).filter(
        Driver.id == driver_id
    ).first()

    if driver is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver not found.",
        )

    records = list_source_coverage(
        db=db,
        driver_id=driver_id,
    )

    return {
        "driver_id": driver.id,
        "driver_code": driver.driver_code,
        "total_records": len(records),
        "coverage_records": records,
    }


@router.get(
    "/{driver_id}/{coverage_id}",
    response_model=SourceCoverageResponse,
    dependencies=[
        Depends(
            require_driver_access(
                "ADMIN",
                "COMPLIANCE_MANAGER",
                "AUDITOR",
                "VIEWER",
            )
        )
    ],
)
def get_coverage_record(
    driver_id: int,
    coverage_id: int,
    db: Session = Depends(get_db),
):
    return get_source_coverage(
        db=db,
        driver_id=driver_id,
        coverage_id=coverage_id,
    )
