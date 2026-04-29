"""
Сервис публикации событий в очередь сообщений
"""
import json
import logging
from typing import Optional, Dict, Any
from datetime import datetime
from kafka import KafkaProducer
from kafka.errors import KafkaError, KafkaTimeoutError
import asyncio
from threading import Thread
import os

from .models import Event, OrderCreatedEvent, EventType


class MessageQueuePublisher:
    """
    Абстрактный класс для публикации сообщений в очередь
    """

    def publish(self, event: Event) -> bool:
        """
        Публикация события в очередь
        Возвращает True при успешной публикации, False при ошибке
        """
        raise NotImplementedError


class KafkaEventPublisher(MessageQueuePublisher):
    """
    Реализация публикатора событий для Apache Kafka
    """

    def __init__(self,
                 bootstrap_servers: str = None,
                 topic: str = "events",
                 max_retries: int = 3):
        """
        Инициализация Kafka продюсера

        Args:
            bootstrap_servers: Список серверов Kafka (через запятую)
            topic: Топик для публикации событий
            max_retries: Максимальное количество попыток отправки
        """
        self.bootstrap_servers = bootstrap_servers or os.getenv(
            "KAFKA_BOOTSTRAP_SERVERS",
            "localhost:9092"
        )
        self.topic = topic
        self.max_retries = max_retries
        self.logger = logging.getLogger(__name__)
        self._producer: Optional[KafkaProducer] = None

    @property
    def producer(self) -> KafkaProducer:
        """Ленивая инициализация продюсера Kafka"""
        if self._producer is None:
            try:
                self._producer = KafkaProducer(
                    bootstrap_servers=self.bootstrap_servers.split(','),
                    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                    acks='all',
                    retries=self.max_retries,
                    request_timeout_ms=5000
                )
                self.logger.info(f"Kafka producer initialized for {self.bootstrap_servers}")
            except Exception as e:
                self.logger.error(f"Failed to initialize Kafka producer: {e}")
                raise
        return self._producer

    def publish(self, event: Event) -> bool:
        """
        Публикация события в Kafka

        Args:
            event: Событие для публикации

        Returns:
            bool: True если успешно, False если ошибка
        """
        # Валидация заголовков должна быть перед отправкой
        try:
            self._validate_headers(event.headers)
        except ValueError as e:
            self.logger.error(f"Event validation failed: {e}")
            return False

        for attempt in range(self.max_retries + 1):
            try:
                # Подготовка данных для отправки
                message = event.to_dict()

                # Определение ключа сообщения (для партиционирования)
                key = event.headers.get('correlation_id', event.event_id).encode('utf-8')

                # Отправка сообщения
                future = self.producer.send(
                    topic=self.topic,
                    key=key,
                    value=message
                )

                # Ожидание подтверждения
                record_metadata = future.get(timeout=10)

                self.logger.info(
                    f"Event {event.event_id} published successfully to "
                    f"topic {record_metadata.topic}, "
                    f"partition {record_metadata.partition}, "
                    f"offset {record_metadata.offset}"
                )

                return True

            except KafkaTimeoutError as e:
                self.logger.warning(f"Attempt {attempt + 1}: Kafka timeout - {e}")
                if attempt == self.max_retries:
                    self.logger.error(f"Failed to publish event after {self.max_retries} retries")
                    return False

            except KafkaError as e:
                self.logger.error(f"Kafka error: {e}")
                return False

            except Exception as e:
                self.logger.error(f"Unexpected error: {e}")
                return False

        return False

    def _validate_headers(self, headers: Optional[Dict[str, str]]) -> None:
        """Валидация заголовков события"""
        if headers:
            if 'correlation_id' not in headers:
                raise ValueError("Missing required header: correlation_id")

    def publish_order_created(self, order_event: OrderCreatedEvent) -> bool:
        """
        Публикация события создания заказа

        Args:
            order_event: Событие создания заказа

        Returns:
            bool: True если успешно, False если ошибка
        """
        event = order_event.to_event()
        return self.publish(event)

    async def publish_async(self, event: Event) -> bool:
        """
        Асинхронная публикация события

        Args:
            event: Событие для публикации

        Returns:
            bool: True если успешно, False если ошибка
        """
        loop = asyncio.get_event_loop()

        # Запуск синхронного кода в отдельном потоке
        result = await loop.run_in_executor(
            None,
            self.publish,
            event
        )

        return result

    def close(self):
        """Закрытие продюсера Kafka"""
        if self._producer:
            self._producer.flush(timeout=10)
            self._producer.close()
            self._producer = None
            self.logger.info("Kafka producer closed")


class EventPublisherService:
    """
    Сервис публикации событий с поддержкой различных стратегий
    """

    def __init__(self, publisher: MessageQueuePublisher = None):
        """
        Инициализация сервиса

        Args:
            publisher: Реализация публикатора (по умолчанию Kafka)
        """
        self.publisher = publisher or KafkaEventPublisher()
        self.logger = logging.getLogger(__name__)

    def publish_event(self, event_type: EventType, payload: Dict[str, Any],
                      event_id: str = None, headers: Dict[str, str] = None) -> bool:
        """
        Публикация произвольного события

        Args:
            event_type: Тип события
            payload: Данные события
            event_id: Идентификатор события
            headers: Заголовки события

        Returns:
            bool: True если успешно, False если ошибка
        """
        if event_id is None:
            import uuid
            event_id = str(uuid.uuid4())

        event = Event(
            event_type=event_type,
            payload=payload,
            event_id=event_id,
            timestamp=datetime.now(),
            headers=headers
        )

        return self.publisher.publish(event)

    def publish_order_created(self, order_id: str, customer_id: str,
                              total_amount: float, items: list) -> bool:
        """
        Публикация события создания заказа

        Args:
            order_id: Идентификатор заказа
            customer_id: Идентификатор клиента
            total_amount: Общая сумма заказа
            items: Список товаров в заказе

        Returns:
            bool: True если успешно, False если ошибка
        """
        order_event = OrderCreatedEvent(
            order_id=order_id,
            customer_id=customer_id,
            total_amount=total_amount,
            items=items
        )

        return self.publisher.publish_order_created(order_event)

    def save_event_to_file(self, event: Event, filename: str = "events_backup.json") -> bool:
        """
        Резервное сохранение события в файл (для демонстрации мокирования файловой системы)

        Args:
            event: Событие для сохранения
            filename: Имя файла

        Returns:
            bool: True если успешно, False если ошибка
        """
        try:
            import os
            # Проверка существования директории
            os.makedirs(os.path.dirname(filename) or '.', exist_ok=True)

            # Запись в файл
            with open(filename, 'a', encoding='utf-8') as f:
                f.write(event.to_json() + '\n')

            self.logger.info(f"Event {event.event_id} saved to {filename}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to save event to file: {e}")
            return False