from typing import Annotated

import structlog
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.db.database import get_session
from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceSummary, StatusUpdate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter()
logger = structlog.get_logger("netpulse.routes")


def get_service(session: Annotated[Session, Depends(get_session, scope="function")]) -> DeviceService:
    return DeviceService(SQLAlchemyDeviceRepository(session))


Service = Annotated[DeviceService, Depends(get_service, scope="function")]


@router.post("/devices", response_model=DeviceResponse, status_code=201, responses={409: {"description": "Device already exists"}})
def register_device(device: DeviceCreate, service: Service):
    logger.info("device_registration_requested", device_id=device.device_id)
    return service.register(device)


@router.get("/devices", response_model=list[DeviceResponse])
def list_devices(service: Service):
    return service.list_devices()


@router.get("/devices/summary", response_model=DeviceSummary)
def device_summary(service: Service):
    return service.get_device_summary()


@router.get("/devices/{device_id}", response_model=DeviceResponse, responses={404: {"description": "Device not found"}})
def get_device(device_id: str, service: Service):
    return service.get_device(device_id)


@router.patch("/devices/{device_id}/status", response_model=DeviceResponse, responses={404: {"description": "Device not found"}})
def update_device_status(device_id: str, update: StatusUpdate, service: Service):
    return service.update_status(device_id, update.status)


@router.get("/devices/{device_id}/probe", responses={404: {"description": "Device not found"}})
async def probe_device(device_id: str, service: Service):
    await run_in_threadpool(service.get_device, device_id)
    return await simulate_device_probe(device_id)


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(service: Service):
    return service.list_alerts()
