"""
Тесты для сервиса публикации событий с использованием мокирования
"""
import pytest
import json
from unittest.mock import Mock, patch, MagicMock, call, ANY
import asyncio
from datetime import datetime
import os
import tempfile

from src.event_publisher.models import Event, EventType, OrderCreatedEvent
from src.event_publisher.publisher import (
    KafkaEventPublisher,
    EventPublisherService,
    MessageQueuePublisher
)


class TestEventModels:
    """Тесты моделей данных"""

    def test_event_creation(self):
        """Тест создания события"""
        event = Event(
            event_type=EventType.ORDER_CREATED,
            payload={"order_id": "123"},
            event_id="test-123",
            timestamp=datetime.now(),
            headers={"correlation_id": "corr-123"}
        )

        assert event.event_type == EventType.ORDER_CREATED
        assert event.payload["order_id"] == "123"
        assert event.headers["correlation_id"] == "corr-123"

    def test_event_to_json(self):
        """Тест сериализации события в JSON"""
        event = Event(
            event_type=EventType.ORDER_CREATED,
            payload={"test": "data"},
            event_id="test-123",
            timestamp=datetime(2024, 1, 1, 12, 0, 0)
        )

        json_str = event.to_json()
        data = json.loads(json_str)

        assert data["event_type"] == "order.created"
        assert data["event_id"] == "test-123"
        assert data["timestamp"] == "2024-01-01T12:00:00"


class TestKafkaEventPublisher:
    """Тесты для Kafka публикатора с мокированием"""

    @pytest.fixture
    def mock_kafka_producer(self):
        """Фикстура для мокирования KafkaProducer"""
        with patch('src.event_publisher.publisher.KafkaProducer') as mock_producer_class:
            mock_producer = Mock()
            mock_producer_class.return_value = mock_producer
            yield mock_producer

    @pytest.fixture
    def test_event(self):
        """Фикстура для тестового события"""
        return Event(
            event_type=EventType.ORDER_CREATED,
            payload={"order_id": "123", "amount": 100.0},
            event_id="event-123",
            timestamp=datetime.now(),
            headers={"correlation_id": "corr-123"}
        )

    def test_publish_success(self, mock_kafka_producer, test_event):
        """Тест успешной публикации события"""
        # Настройка мока
        mock_future = Mock()
        mock_future.get.return_value = Mock(
            topic="events",
            partition=0,
            offset=100
        )
        mock_kafka_producer.send.return_value = mock_future

        # Создание и тестирование публикатора
        publisher = KafkaEventPublisher(bootstrap_servers="localhost:9092")
        result = publisher.publish(test_event)

        # Проверки
        assert result is True
        mock_kafka_producer.send.assert_called_once_with(
            topic="events",
            key=b"corr-123",
            value=test_event.to_dict()
        )
        mock_future.get.assert_called_once_with(timeout=10)

    def test_publish_kafka_error(self, mock_kafka_producer, test_event):
        """Тест публикации с ошибкой Kafka"""
        # Настройка мока для вызова исключения
        from kafka.errors import KafkaError
        mock_kafka_producer.send.side_effect = KafkaError("Test error")

        publisher = KafkaEventPublisher()
        result = publisher.publish(test_event)

        assert result is False
        mock_kafka_producer.send.assert_called_once()

    def test_publish_timeout_and_retry(self, mock_kafka_producer, test_event):
        """Тест таймаута и повторных попыток публикации"""
        from kafka.errors import KafkaTimeoutError

        # Настройка мока: первые 2 попытки таймаут, 3я успех
        mock_future = Mock()
        mock_future.get.side_effect = [
            KafkaTimeoutError("Timeout 1"),
            KafkaTimeoutError("Timeout 2"),
            Mock(topic="events", partition=0, offset=100)
        ]
        mock_kafka_producer.send.return_value = mock_future

        publisher = KafkaEventPublisher(max_retries=2)
        result = publisher.publish(test_event)

        assert result is True
        assert mock_kafka_producer.send.call_count == 3
        assert mock_future.get.call_count == 3

    def test_publish_exceed_max_retries(self, mock_kafka_producer, test_event):
        """Тест превышения максимального количества попыток"""
        from kafka.errors import KafkaTimeoutError

        # Все попытки заканчиваются таймаутом
        mock_future = Mock()
        mock_future.get.side_effect = KafkaTimeoutError("Always timeout")
        mock_kafka_producer.send.return_value = mock_future

        publisher = KafkaEventPublisher(max_retries=2)
        result = publisher.publish(test_event)

        assert result is False
        assert mock_kafka_producer.send.call_count == 3  # 1 начальная + 2 ретрая

    def test_publish_with_invalid_headers(self, mock_kafka_producer):
        """Тест публикации с некорректными заголовками"""
        event = Event(
            event_type=EventType.ORDER_CREATED,
            payload={},
            event_id="test-123",
            timestamp=datetime.now(),
            headers={"wrong_header": "value"}  # Нет correlation_id
        )

        publisher = KafkaEventPublisher()
        result = publisher.publish(event)

        # Должно вернуть False из-за ошибки валидации
        # В новой реализации валидация происходит ДО отправки
        assert result is False
        # Метод send НЕ должен вызываться, так как валидация не прошла
        mock_kafka_producer.send.assert_not_called()

    def test_validation_before_send(self, mock_kafka_producer):
        """Тест, что валидация заголовков происходит ДО отправки сообщения"""
        # Тестируем 2 сценария:

        # 1. Неправильные заголовки - отправки не должно быть
        invalid_event = Event(
            event_type=EventType.ORDER_CREATED,
            payload={"test": "data"},
            event_id="invalid-123",
            timestamp=datetime.now(),
            headers={"wrong_header": "value"}  # Нет correlation_id
        )

        publisher = KafkaEventPublisher()

        # Настраиваем мок для отслеживания вызовов
        send_mock = Mock()
        mock_kafka_producer.send = send_mock

        result1 = publisher.publish(invalid_event)

        assert result1 is False
        send_mock.assert_not_called()

        # 2. Правильные заголовки - отправка должна произойти
        valid_event = Event(
            event_type=EventType.ORDER_CREATED,
            payload={"test": "data"},
            event_id="valid-123",
            timestamp=datetime.now(),
            headers={"correlation_id": "corr-123"}  # Есть correlation_id
        )

        # Настраиваем успешную отправку
        mock_future = Mock()
        mock_future.get.return_value = Mock(topic="events", partition=0, offset=100)
        send_mock.return_value = mock_future

        result2 = publisher.publish(valid_event)

        assert result2 is True
        send_mock.assert_called_once()

    def test_publish_order_created(self, mock_kafka_producer):
        """Тест публикации события создания заказа"""
        # Настройка успешной отправки
        mock_future = Mock()
        mock_future.get.return_value = Mock(topic="events", partition=0, offset=100)
        mock_kafka_producer.send.return_value = mock_future

        publisher = KafkaEventPublisher()

        # Создание события заказа
        order_event = OrderCreatedEvent(
            order_id="order-123",
            customer_id="cust-456",
            total_amount=299.99,
            items=[{"product_id": "prod-1", "quantity": 2}]
        )

        result = publisher.publish_order_created(order_event)

        assert result is True
        mock_kafka_producer.send.assert_called_once()

        # Проверка аргументов вызова
        call_args = mock_kafka_producer.send.call_args
        assert call_args[1]['topic'] == "events"

        # Проверка значения (должно содержать данные заказа)
        value = call_args[1]['value']
        assert value['event_type'] == "order.created"
        assert value['payload']['order_id'] == "order-123"
        assert value['payload']['total_amount'] == 299.99

    @pytest.mark.asyncio
    async def test_async_publish(self, mock_kafka_producer, test_event):
        """Тест асинхронной публикации"""
        # Настройка успешной отправки
        mock_future = Mock()
        mock_future.get.return_value = Mock(topic="events", partition=0, offset=100)
        mock_kafka_producer.send.return_value = mock_future

        publisher = KafkaEventPublisher()
        result = await publisher.publish_async(test_event)

        assert result is True
        mock_kafka_producer.send.assert_called_once()


class TestEventPublisherService:
    """Тесты сервиса публикации событий"""

    @pytest.fixture
    def mock_publisher(self):
        """Фикстура для мокированного публикатора"""
        mock = Mock()
        mock.publish = Mock(return_value=True)
        # Добавляем метод publish_order_created для тестирования
        mock.publish_order_created = Mock(return_value=True)
        return mock

    @pytest.fixture
    def service(self, mock_publisher):
        """Фикстура для сервиса с мокированным публикатором"""
        return EventPublisherService(publisher=mock_publisher)

    def test_publish_event_success(self, service, mock_publisher):
        """Тест успешной публикации события через сервис"""
        # Настройка мока
        mock_publisher.publish.return_value = True

        result = service.publish_event(
            event_type=EventType.ORDER_CREATED,
            payload={"order_id": "123"},
            event_id="test-123",
            headers={"correlation_id": "corr-123"}
        )

        assert result is True
        mock_publisher.publish.assert_called_once()

        # Проверка переданного события
        event_arg = mock_publisher.publish.call_args[0][0]
        assert event_arg.event_type == EventType.ORDER_CREATED
        assert event_arg.payload["order_id"] == "123"
        assert event_arg.headers["correlation_id"] == "corr-123"

    def test_publish_event_failure(self, service, mock_publisher):
        """Тест неудачной публикации через сервис"""
        mock_publisher.publish.return_value = False

        result = service.publish_event(
            event_type=EventType.ORDER_CREATED,
            payload={"order_id": "123"}
        )

        assert result is False

    def test_publish_order_created(self, service, mock_publisher):
        """Тест публикации события создания заказа через сервис"""
        # В этом тесте используем publish_order_created мока
        mock_publisher.publish_order_created.return_value = True

        result = service.publish_order_created(
            order_id="order-123",
            customer_id="cust-456",
            total_amount=299.99,
            items=[{"product_id": "prod-1", "quantity": 1}]
        )

        assert result is True
        mock_publisher.publish_order_created.assert_called_once()

        # Проверка аргументов
        order_event = mock_publisher.publish_order_created.call_args[0][0]
        assert isinstance(order_event, OrderCreatedEvent)
        assert order_event.order_id == "order-123"
        assert order_event.total_amount == 299.99

    def test_save_event_to_file(self, service):
        """Тест сохранения события в файл с мокированием файловой системы"""
        test_event = Event(
            event_type=EventType.ORDER_CREATED,
            payload={"test": "data"},
            event_id="file-test-123",
            timestamp=datetime.now()
        )

        # Мокирование операций с файловой системой
        with patch('builtins.open', create=True) as mock_open:
            with patch('os.makedirs') as mock_makedirs:
                # Настройка мока для успешной записи
                mock_file = Mock()
                mock_open.return_value.__enter__.return_value = mock_file

                result = service.save_event_to_file(test_event, "test_events.json")

                assert result is True
                mock_makedirs.assert_called_once_with('.', exist_ok=True)
                mock_open.assert_called_once_with("test_events.json", 'a', encoding='utf-8')
                mock_file.write.assert_called_once()

                # Проверка записанных данных
                write_call = mock_file.write.call_args[0][0]
                assert '"event_id": "file-test-123"' in write_call
                assert '"event_type": "order.created"' in write_call

    def test_save_event_to_file_failure(self, service):
        """Тест ошибки при сохранении события в файл"""
        test_event = Event(
            event_type=EventType.ORDER_CREATED,
            payload={"test": "data"},
            event_id="file-test-123",
            timestamp=datetime.now()
        )

        # Мокирование вызова исключения при открытии файла
        with patch('builtins.open', side_effect=IOError("Disk error")):
            result = service.save_event_to_file(test_event, "test_events.json")

            assert result is False


class TestMockingStrategies:
    """Дополнительные тесты для демонстрации различных стратегий мокирования"""

    def test_mocking_environment_variables(self):
        """Тест мокирования переменных окружения"""
        with patch.dict(os.environ, {'KAFKA_BOOTSTRAP_SERVERS': 'test:9092'}):
            publisher = KafkaEventPublisher()

            # В реальном коде это использовалось бы для инициализации
            # Здесь просто проверяем, что переменная окружения читается
            assert 'KAFKA_BOOTSTRAP_SERVERS' in os.environ
            assert os.environ['KAFKA_BOOTSTRAP_SERVERS'] == 'test:9092'

    def test_mocking_datetime(self):
        """Тест мокирования времени"""
        fixed_datetime = datetime(2024, 1, 1, 12, 0, 0)

        with patch('src.event_publisher.publisher.datetime') as mock_datetime:
            mock_datetime.now.return_value = fixed_datetime

            # Создание сервиса
            service = EventPublisherService(publisher=Mock())

            # Публикация события - будет использовать замокированное время
            service.publish_event(
                event_type=EventType.ORDER_CREATED,
                payload={"test": "data"},
                event_id="test-123"
            )

            # Проверка, что now() был вызван
            mock_datetime.now.assert_called_once()

    def test_mocking_multiple_calls(self):
        """Тест мокирования нескольких вызовов с разными результатами"""
        mock_publisher = Mock()

        # Настройка разных возвращаемых значений для последовательных вызовов
        mock_publisher.publish.side_effect = [True, False, True]

        service = EventPublisherService(publisher=mock_publisher)

        results = []
        for i in range(3):
            result = service.publish_event(
                event_type=EventType.ORDER_CREATED,
                payload={"order_id": f"order-{i}"},
                event_id=f"event-{i}"
            )
            results.append(result)

        assert results == [True, False, True]
        assert mock_publisher.publish.call_count == 3

    def test_verifying_call_arguments(self):
        """Тест проверки аргументов вызова мок-объекта"""
        mock_publisher = Mock()
        service = EventPublisherService(publisher=mock_publisher)

        # Выполнение тестируемого действия
        service.publish_event(
            event_type=EventType.ORDER_CREATED,
            payload={"order_id": "123", "amount": 100.0},
            event_id="test-event",
            headers={"correlation_id": "test-corr"}
        )

        # Проверка, что метод был вызван
        mock_publisher.publish.assert_called_once()

        # Проверка аргументов вызова
        call_args = mock_publisher.publish.call_args

        # Проверка, что был передан объект Event
        event_arg = call_args[0][0]
        assert isinstance(event_arg, Event)
        assert event_arg.event_type == EventType.ORDER_CREATED
        assert event_arg.payload["order_id"] == "123"
        assert event_arg.headers["correlation_id"] == "test-corr"

        # Альтернативный способ проверки с использованием ANY
        from unittest.mock import ANY
        mock_publisher.publish.assert_called_once_with(ANY)

        # Проверка с использованием матчеров
        args, kwargs = mock_publisher.publish.call_args
        assert args[0].event_id == "test-event"
        assert args[0].payload == {"order_id": "123", "amount": 100.0}