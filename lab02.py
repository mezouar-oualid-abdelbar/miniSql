import os, struct, json

# constants

PAGE_SIZE = 4096  # Each page is 4 KB

# sample rows per table
sample_records = {
    "Employee": [
        {"id": 1, "name": "walid", "salary": 1000.0, "age": 25, "Location": "Ghardaia"},
        {"id": 2, "name": "amy", "salary": 1500.5, "age": 30, "Location": "Algiers"},
    ],
    "Dept": [
        {"id": 1, "name": "IT", "Location": "Floor 1"},
        {"id": 2, "name": "HR", "Location": "Floor 2"},
    ],
}


# =======================================================================================

# main functions to read and write pages

def create_heap_file(file_name):
    if not os.path.exists(file_name):
        with open(file_name, 'wb') as f:  # Open in write-binary mode
            f.write(b'\x00' * PAGE_SIZE)

        print("Heap file created successfully!")
    else:
        print("Heap file already exists!")


def read_page(file_name, page_number):
    """Read a specific page (4 KB) from the heap file given the page number."""
    # Check if the file has enough pages to contain the requested page
    file_size = os.path.getsize(file_name)
    last_page_number = file_size // PAGE_SIZE - 1

    if page_number > last_page_number:
        raise ValueError(f"Page {page_number} does not exist in the file.")

    with open(file_name, 'rb') as f:
        f.seek(page_number * PAGE_SIZE)  # Go to the start of the specified page
        page_data = f.read(PAGE_SIZE)  # Read the 4 KB page
    return page_data


def append_page(file_name, page_data):
    """Appends the provided page data to the end of the file."""
    if len(page_data) != PAGE_SIZE:
        raise ValueError(f"Page data must be exactly {PAGE_SIZE} bytes.")

    with open(file_name, 'ab') as f:  # Open in append-binary mode
        f.write(page_data)  # Append the page data to the end of the file


def write_page(file_name, page_number, page_data):
    """Write data to a specific page in the heap file."""
    # Check if the file has enough pages to contain the requested page
    file_size = os.path.getsize(file_name)
    last_page_number = file_size // PAGE_SIZE - 1

    if page_number > last_page_number:
        raise ValueError(f"Page {page_number} does not exist in the file.")
    if len(page_data) != PAGE_SIZE:
        raise ValueError(f"Data must be exactly {PAGE_SIZE} bytes long.")

    with open(file_name, 'r+b') as f:  # Open for reading and writing in binary mode
        f.seek(page_number * PAGE_SIZE)  # Go to the start of the specified page
        f.write(page_data)  # Write the data to the page


# =======================================================================================

# encode decode

with open("schema.json", "r", encoding="utf-8") as file:
    schema = json.load(file)

# Access values like a standard Python dictionary
print(schema)


def get_table_schema(schema, table_name):
    for table in schema:
        if table["table_name"] == table_name:
            return table

    raise Exception("Table does not exist")


def get_file_name(schema, table_name):
    return get_table_schema(schema, table_name)["file_name"]


def encode_record(record_dict, table_name, schema) -> bytes:
    encoded = b""
    table_schema = get_table_schema(schema, table_name)

    for field in table_schema["fields"]:
        val = record_dict[field["name"]]

        if field["type"] == "int":
            encoded += val.to_bytes(4, "big", signed=True)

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

        else:
            raise Exception(f"Unknown field type '{field['type']}'")

    return encoded


def decode_record(record_bytes, table_name, schema) -> dict:
    start = 0
    record = {}
    table_schema = get_table_schema(schema, table_name)

    for field in table_schema["fields"]:
        name = field["name"]
        ftype = field["type"]

        if ftype == "int":
            record[name] = int.from_bytes(record_bytes[start:start + 4], "big", signed=True)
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


# =======================================================================================

# calculate free space on page

def Calculate_free_space(page_data):
    record_count = int.from_bytes(page_data[4092:4094], 'big')
    free_space_offset = int.from_bytes(page_data[4094:4096], 'big')

    slot_position = 4092 - record_count * 4

    return slot_position - free_space_offset


# =======================================================================================

# insert into table

def insert_record_data_to_page_data(page_data, record_data):
    data_length = len(record_data)

    if Calculate_free_space(page_data) < data_length + 4:
        raise ValueError("Not enough free space")

    free_space_offset = int.from_bytes(page_data[4094:4096], 'big')
    record_count = int.from_bytes(page_data[4092:4094], 'big') + 1
    slot_position = 4092 - record_count * 4

    page = bytearray(page_data)
    page[free_space_offset:free_space_offset + data_length] = record_data
    page[slot_position:slot_position + 2] = free_space_offset.to_bytes(2, 'big')
    page[slot_position + 2:slot_position + 4] = data_length.to_bytes(2, 'big')
    page[4092:4094] = record_count.to_bytes(2, 'big')
    page[4094:4096] = (free_space_offset + data_length).to_bytes(2, 'big')

    return bytes(page)


def insert_record_to_file(file_name, record_data):
    # Use the first page that has enough free space
    page_count = os.path.getsize(file_name) // PAGE_SIZE

    for i in range(page_count):
        page_data = read_page(file_name, i)

        if Calculate_free_space(page_data) >= len(record_data) + 4:
            write_page(file_name, i, insert_record_data_to_page_data(page_data, record_data))
            return

    new_page = b'\x00' * PAGE_SIZE
    append_page(file_name, insert_record_data_to_page_data(new_page, record_data))


# =======================================================================================

# select from table

def get_all_record_from_page(page_data):
    # Retrieve all records from the specified page_data.
    records = []

    records_count = int.from_bytes(page_data[4092:4094], 'big')

    for i in range(records_count):
        slot = 4092 - (i + 1) * 4
        record_start = int.from_bytes(page_data[slot:slot + 2], 'big')
        record_size = int.from_bytes(page_data[slot + 2:slot + 4], 'big')

        records.append(page_data[record_start:record_start + record_size])

    return records


def get_record_from_page(page_data, record_id, table_name, schema):
    for record in get_all_record_from_page(page_data):
        decoded_record = decode_record(record, table_name, schema)
        if decoded_record["id"] == record_id:
            return decoded_record
    return None


def get_record_from_file(file_name, record_id, table_name, schema):
    page_count = os.path.getsize(file_name) // PAGE_SIZE

    for i in range(page_count):
        record = get_record_from_page(read_page(file_name, i), record_id, table_name, schema)
        if record is not None:
            return record

    return None


def get_all_record_from_file(file_name):  # select all
    records = []
    page_count = os.path.getsize(file_name) // PAGE_SIZE

    for i in range(page_count):
        records.extend(get_all_record_from_page(read_page(file_name, i)))

    return records


# =======================================================================================

# apply

for table_name, records in sample_records.items():
    file_name = get_file_name(schema, table_name)
    create_heap_file(file_name)

    # only seed an empty table, so re-running doesn't duplicate rows
    if not get_all_record_from_file(file_name):
        for record in records:
            insert_record_to_file(file_name, encode_record(record, table_name, schema))

    print(f"\n========== {table_name} ({file_name}) ==========\n")

    for record in get_all_record_from_file(file_name):
        print(decode_record(record, table_name, schema))

    print("\nid 2:", get_record_from_file(file_name, 2, table_name, schema))