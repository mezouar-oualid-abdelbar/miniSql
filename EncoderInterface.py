import json
import struct
from abc import ABC, abstractmethod
from typing import Any

# Load schema
with open("schema.json", "r", encoding="utf-8") as file:
    schema = json.load(file)


def get_table_schema(schema: list[dict], table_name: str) -> dict:
    for table in schema:
        if table["table_name"] == table_name:
            return table
    raise ValueError(f"Table '{table_name}' does not exist")


# ==========================================
# 1. Product Interface (FieldEncoder)
# ==========================================
class FieldEncoder(ABC):
    @abstractmethod
    def encode(self, val: Any, field: dict) -> bytes:
        pass


# ==========================================
# 2. Concrete Products
# ==========================================
class IntEncoder(FieldEncoder):
    def encode(self, val: int, field: dict) -> bytes:
        return val.to_bytes(4, "big", signed=True)


class FloatEncoder(FieldEncoder):
    def encode(self, val: float, field: dict) -> bytes:
        return struct.pack(">f", val)


class CharEncoder(FieldEncoder):
    def encode(self, val: Any, field: dict) -> bytes:
        raw_bytes = str(val).encode("utf-8")
        if len(raw_bytes) > field["size"]:
            raise ValueError(
                f"Field '{field['name']}' exceeds max size {field['size']}"
            )
        return raw_bytes.ljust(field["size"], b"\x00")


class VarcharEncoder(FieldEncoder):
    def encode(self, val: Any, field: dict) -> bytes:
        raw_bytes = str(val).encode("utf-8")
        if "size" in field and len(raw_bytes) > field["size"]:
            raise ValueError(
                f"Field '{field['name']}' exceeds max size {field['size']}"
            )
        return len(raw_bytes).to_bytes(4, "big") + raw_bytes


# ==========================================
# 3. Factory Interface
# ==========================================
class EncoderFactory(ABC):
    @abstractmethod
    def create_encoder(self, field_type: str) -> FieldEncoder:
        pass


# ==========================================
# 4. Concrete Factory
# ==========================================
class DefaultEncoderFactory(EncoderFactory):
    def __init__(self):
        self._registry: dict[str, type[FieldEncoder]] = {
            "int": IntEncoder,
            "float": FloatEncoder,
            "char": CharEncoder,
            "varchar": VarcharEncoder,
        }

    def register(self, field_type: str, encoder_cls: type[FieldEncoder]) -> None:
        """Registers a new encoder class for a custom data type."""
        self._registry[field_type] = encoder_cls

    def create_encoder(self, field_type: str) -> FieldEncoder:
        encoder_cls = self._registry.get(field_type)
        if not encoder_cls:
            raise ValueError(f"Unsupported field type: '{field_type}'")
        return encoder_cls()


# ==========================================
# 5. Client (RecordEncoder)
# ==========================================
class RecordEncoder:
    def __init__(self, factory: EncoderFactory):
        self.factory = factory

    def encode_record(
        self, record_dict: dict, table_name: str, schema: list[dict]
    ) -> bytes:
        encoded = b""
        table_schema = get_table_schema(schema, table_name)

        for field in table_schema["fields"]:
            encoder = self.factory.create_encoder(field["type"])
            val = record_dict[field["name"]]
            encoded += encoder.encode(val, field)

        return encoded


# ==========================================
# 6. Execution
# ==========================================
if __name__ == "__main__":
    factory = DefaultEncoderFactory()
    encoder = RecordEncoder(factory)

    byte_record = encoder.encode_record(
        {
            "id": 12,
            "name": "Alice",
            "salary": 30.5,
            "age": 20,
            "Location": "El-oued",
        },
        "Employee",
        schema,
    )

    print(byte_record)
