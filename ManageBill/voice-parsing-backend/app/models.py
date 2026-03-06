from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class MenuItem(BaseModel):
    id: str
    name: str
    category: str
    price: float
    # Các field khác từ Firestore (optional)
    tax: Optional[float] = None
    costPrice: Optional[float] = None
    fixedCost: Optional[float] = None

class ParseRequest(BaseModel):
    text: str
    menuItems: List[MenuItem]
    currentCategory: Optional[str] = None

class MatchedItem(BaseModel):
    menuItemId: str
    quantity: int
    name: str
    confidence: float
    originalDishName: str

class UnmatchedItem(BaseModel):
    dishName: str
    quantity: int

class ParseResponse(BaseModel):
    matchedItems: List[MatchedItem]
    unmatchedItems: List[UnmatchedItem]
    transcript: str

class TranscribeResponse(BaseModel):
    """Simple response chỉ trả về transcript"""
    text: str

