## Установка и запуск

### Установка зависимостей
```bash
pip install -r requirements.txt
```
# Тесты 
### Все тесты
```bash
pytest tests/ -v
```

### С покрытием кода
```bash
pytest tests/ --cov=src.event_publisher --cov-report=html
```

### Конкретный тестовый класс
```bash
pytest tests/test_event_publisher.py::TestKafkaEventPublisher -v
```

### Тесты с маркером асинхронности
```bash
pytest tests/test_event_publisher.py -m asyncio -v
```