from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SwitchChangeDraft:
    inventory_type: str
    switch_id: int
    switch_name: str
    switch_ip: str
    port: str
    description: str
    enable_port: bool


@dataclass
class DashboardCard:
    label: str
    value: str
    status: str
    detail: str
