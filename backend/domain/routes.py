"""Compose strike inventory and simulated roll custody."""
from fastapi import APIRouter
from domain import case_routes,check_routes,inventory_routes,recognition_routes

router=APIRouter()
for group in (inventory_routes,check_routes,case_routes,recognition_routes):
    router.include_router(group.router)
