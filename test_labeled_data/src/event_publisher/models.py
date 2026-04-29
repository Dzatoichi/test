"""
Модели данных для сервиса публикации событий
"""
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional
import json


class EventType(str, Enum):
    """Типы событий, поддерживаемые системой"""
    ORDER_CREATED = "order.created"
    ORDER_UPDATED = "order.updated"
    ORDER_CANCELLED = "order.cancelled"
    PAYMENT_PROCESSED = "payment.processed"
    SHIPMENT_SENT = "shipment.sent"


@dataclass
class Event:
    """
    Базовая модель события для отправки в очередь сообщений
    """
    event_type: EventType
    payload: Dict[str, Any]
    event_id: str
    timestamp: datetime
    source: str = "order-service"
    version: str = "1.0"
    headers: Optional[Dict[str, str]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Преобразование события в словарь для сериализации"""
        result = asdict(self)
        result['timestamp'] = self.timestamp.isoformat()
        result['event_type'] = self.event_type.value
        return result

    def to_json(self) -> str:
        """Сериализация события в JSON"""
        return json.dumps(self.to_dict(), ensure_ascii=False)


class OrderCreatedEvent:
    """Специализированный класс для события создания заказа"""

    def __init__(self, order_id: str, customer_id: str, total_amount: float, items: list):
        self.order_id = order_id
        self.customer_id = customer_id
        self.total_amount = total_amount
        self.items = items
        self.timestamp = datetime.now()

    def to_event(self) -> Event:
        """Преобразование в базовое событие"""
        payload = {
            "order_id": self.order_id,
            "customer_id": self.customer_id,
            "total_amount": self.total_amount,
            "items": self.items,
            "currency": "USD"
        }

        headers = {
            "correlation_id": self.order_id,
            "content_type": "application/json"
        }

        return Event(
            event_type=EventType.ORDER_CREATED,
            payload=payload,
            event_id=f"order_{self.order_id}_{int(self.timestamp.timestamp())}",
            timestamp=self.timestamp,
            headers=headers
        )