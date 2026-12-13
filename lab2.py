import json , struct

with open("schema.json", "r", encoding="utf-8") as file:
    data = json.load(file)

# Access values like a standard Python dictionary
print(data)

def get_table_schema(schema,table_name):
    for table in schema:
        if table["table_name"] == table_name:
            return table

    raise Exception("Table does not exist")


import struct


def encode_record(record_dict , table_name , schema ) -> bytes:
    encoded = b""
    table_schema = get_table_schema(schema, table_name)

    for field in table_schema["fields"]:
        val = record_dict[field["name"]]

        if field["type"] == "int":
            encoded += val.to_bytes(4, "big")

        elif field["type"] == "float":
            encoded += struct.pack(">f", val)

        elif field["type"] == "char":
            raw_bytes = str(val).encode("utf-8")
            if len(raw_bytes) > field["size"]:
                raise Exception(f"Field '{field['name']}' exceeds max size {field['size']}")
            encoded += raw_bytes.ljust(field["size"], b"\x00")

        elif field["type"] == "varchar":
            raw_bytes = str(val).encode("utf-8")
            if "size" in field and len(raw_bytes) > field["size"]:
                raise Exception(f"Field '{field['name']}' exceeds max size {field['size']}")
            encoded += len(raw_bytes).to_bytes(4, "big")
            encoded += raw_bytes

    return encoded


def decode_record(record_bytes , table_name , schema) -> dict:
    start = 0
    record = {}
    table_schema = get_table_schema(schema, table_name)

    for field in table_schema["fields"]:
        name = field["name"]
        ftype = field["type"]

        if ftype == "int":
            record[name] = int.from_bytes(record_bytes[start:start + 4], "big")
            start += 4

        elif ftype == "float":
            record[name] = struct.unpack(">f", record_bytes[start:start + 4])[0]
            start += 4

        elif ftype == "char":
            size = field["size"]
            record[name] = record_bytes[start:start + size].rstrip(b"\x00").decode("utf-8")
            start += size

        elif ftype == "varchar":
            size = int.from_bytes(record_bytes[start:start + 4], "big")
            start += 4
            record[name] = record_bytes[start:start + size].decode("utf-8")
            start += size

    return record

#=========================================================


record = {
    "id": 12,
    "name": "Alice",
    "salary": 30.5,
    "age": 20,
    "Location":"El-oued"
}


byte_record = encode_record(record, "Employee",data)

print(byte_record)

record = decode_record(byte_record, "Employee",data)

print(record)
