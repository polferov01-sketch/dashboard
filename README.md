# ObjectDB — база и Python API

Реализация локальной SQLite-базы и Python-слоя для иерархических объектов и принадлежащих им характеристик.

## Требования

- Python 3.11 или новее.
- Для работы с базой используются только модули стандартной библиотеки Python.
- Для запуска тестов требуется pytest.

## Установка для разработки

Из корня репозитория:

~~~bash
python -m venv .venv
~~~

Windows:

~~~powershell
.venv\Scripts\activate
~~~

Linux/macOS:

~~~bash
source .venv/bin/activate
~~~

~~~bash
python -m pip install -e ".[test]"
pytest
~~~

## Быстрый пример

~~~python
from objectdb import AttributeService, Database, ObjectService

# Путь к файлу постоянной базы данных.
database = Database("data/objects.sqlite3")
database.initialize()  # Безопасно вызывать повторно.

objects = ObjectService(database)
attributes = AttributeService(database)

plant = objects.create_object(name="Производственная площадка")
pump = objects.create_object(
    name="Насос",
    designation="Н-101",
    parent_id=plant.id,
)
attributes.create_attribute(pump.id, "Тип", "Центробежный")

print(objects.list_children(plant.id))
print(attributes.list_attributes(pump.id))
~~~

## Публичные сервисы

ObjectService предоставляет создание, чтение, изменение, перемещение и удаление объектов, получение корневых объектов, дочерних объектов и потомков.

AttributeService предоставляет создание, чтение, изменение, удаление и получение характеристик объекта. Названия характеристик уникальны в пределах одного объекта. Пустые и состоящие из пробельных символов названия или значения отклоняются.

Сервисы — основной прикладной интерфейс для пользовательского интерфейса и будущих интеграций. UI и внешние компоненты не должны обращаться к SQLite и репозиториям напрямую.

## Правила удаления и перемещения

- Перемещение меняет только parent_id перемещаемого объекта.
- Перемещение в самого себя или собственного потомка запрещено.
- При удалении объекта его непосредственные дети становятся корневыми; их собственные ветви сохраняются.
- Характеристики удаляемого объекта удаляются вместе с ним.

## Структура

- src/objectdb/schema.sql — SQL-схема, ограничения, индексы и триггер защиты иерархии.
- src/objectdb/database.py — соединения, транзакции и инициализация.
- src/objectdb/repositories.py — SQL-запросы.
- src/objectdb/services.py — прикладные операции и проверка бизнес-правил.
- src/objectdb/models.py — неизменяемые модели результатов.
- tests/ — автоматические тесты.

История изменений, поиск по документам, резервное копирование, графический интерфейс и интеграция Ollama/Qwen в этот этап не входят.
