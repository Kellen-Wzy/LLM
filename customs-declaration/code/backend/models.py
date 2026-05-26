from pydantic import BaseModel
from typing import Optional


class GoodsInfo(BaseModel):
    original_desc: str
    standard_name: str
    quantity: Optional[float] = None
    unit: Optional[str] = None
    spec: Optional[str] = None
    remarks: Optional[str] = None


class CustomsResult(BaseModel):
    original_desc: str
    standard_name: str
    quantity: Optional[float] = None
    unit: Optional[str] = None
    hs_code: str
    tariff_rate: Optional[str] = None
    elements: list[str] = []
    confidence: Optional[float] = None


class FeedbackItem(BaseModel):
    original_desc: str
    standard_name: str
    hs_code: str
    tariff_rate: Optional[str] = None
    elements: list[str] = []
    quantity: Optional[float] = None
    unit: Optional[str] = None
