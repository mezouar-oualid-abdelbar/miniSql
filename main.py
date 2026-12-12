#create the heap file

import os, struct

PAGE_SIZE = 4096  # Each page is 4 KB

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


def Calculate_free_space(page_data):

    # read the the 4095 bytes to know the last record size and start
    record_count_offset = int.from_bytes(
        page_data[4092:4094],
        'big'
    )

    free_space_offset = int.from_bytes(
        page_data[4094:4096],
        'big'
    )

    slot_position = 4092 - record_count_offset * 4

    # use this records to calculate free space
    free_space = slot_position - free_space_offset

    return free_space

def insert_record_data_to_page_data(page_data, record_data):
    # check the free space vs record length
    free_space = Calculate_free_space(page_data)
    record_length = len(record_data) + 4

    if free_space < record_length:
        raise ValueError("Not enough free space")

    # get the free space offset and slot count

    free_space_offset = int.from_bytes( #0
        page_data[4094:4096],
        'big'
    )

    record_count_offset = int.from_bytes( #0
        page_data[4092:4094],
        'big'
    )

    # insert record_data starting from free space offset
    data_bytes = record_data
    data_length = len(data_bytes)
    page_data = (
        page_data[0:free_space_offset] + data_bytes + page_data[
        free_space_offset + data_length:4096
    ]
    )

    # inserting in the new slot entry (offset and length) of the new inserted record

    #start
    record_count_offset = record_count_offset + 1

    record_slot_position = 4092 - (record_count_offset)*4
    page_data = (
        page_data[0:record_slot_position ] + free_space_offset.to_bytes(2,'big')+ page_data[
        record_slot_position+2:4096]
    )

    page_data = (
        page_data[0:record_slot_position+2] + data_length.to_bytes(2,'big') + page_data[
        record_slot_position + 4:4096
    ]
    )


    # updating slot count and free space offset
    record_count_offset = record_count_offset.to_bytes(2, 'big')
    page_data = (
        page_data[0:4092]+ record_count_offset + page_data[4094:4096]


    )

    free_space_offset = free_space_offset + data_length
    free_space_offset = free_space_offset.to_bytes(2, 'big')
    page_data = (
        page_data[0:4094] + free_space_offset
    )

    # returns he page_data with inserted record in bytes format

    return page_data


def insert_record_to_file(file_name, record_data):
    # Get the page that have enough free space
    file_size = os.path.getsize(file_name)

    page_count = file_size // PAGE_SIZE

    for i in range(page_count):
        page_data =read_page(file_name, i)
        page_data_free_space = Calculate_free_space(page_data)

        record_length = len(record_data)
        if page_data_free_space >= record_length + 4:

            page_data = insert_record_data_to_page_data(
                page_data,
                record_data
            )

            # Write updated page back to file
            with open(file_name, 'r+b') as file:
                file.seek(i * PAGE_SIZE)
                file.write(page_data)

            return
    new_page = b'\x00' * PAGE_SIZE

    page_data = insert_record_data_to_page_data(
        new_page,
        record_data
    )

    # Append new page to file
    with open(file_name, 'ab') as file:
        file.write(page_data)
    # write or append the page


# def get_record_from_page(page_data, record_id):

# def get_record_from_file(file_name, page_number, record_id):
#     file_size = os.path.getsize(file_name)
#
#     page_count = file_size // PAGE_SIZE
#
#     for i in range(page_count):
#         page_data = read_page(file_name, i)

def get_all_record_from_page(page_data):
    # Retrieve all records from the specified page_data.
    records = []

    records_count = int.from_bytes(
        page_data[4092:4094],
        'big'
    )

    for i in range(records_count):
        record_offset = 4092 - (i+1)*4
        record_start = int.from_bytes(
            page_data[record_offset:record_offset+2],
        )
        record_size = int.from_bytes(
            page_data[record_offset+2:record_offset+4],
        )

        new_record_data = page_data[record_start:record_start+record_size]
        records.append(new_record_data)
    return records
def get_all_record_from_file(file_name):#select all
    records = []
    file_size = os.path.getsize(file_name)

    page_count = file_size // PAGE_SIZE

    for i in range(page_count):
        page_data = read_page(file_name, i)
        new_records = get_all_record_from_page(page_data)
        records.append(new_records)
    return records

# Create the heap file
file_name ='heapfile'
create_heap_file(file_name)

# Read page 0
page_data = read_page(file_name, 0)
free_space = Calculate_free_space(page_data)

# records = [
#     {"id": 1, "name": "walid"},
#     {"id": 2, "name": "the Doctor"},
#     {"id": 3, "name": "amy"},
#     {"id": 4, "name": "habouba"},
#     {"id": 5, "name": "akthem"},
#     {"id": 6, "name": "oi"}
# ]

records = [
    "walid",
    "the Doctor",
    "amy",
    "habouba",
    "akthem",
    "adel"
    "oi",
]


for record in records:
    # record.encode('utf-8') #string
    insert_record_to_file(file_name,  record.encode('utf-8') )

page_data = read_page(file_name, 0)
free_space = Calculate_free_space(page_data)

all_records = get_all_record_from_file(file_name);

print(all_records)
# Extract the free_space_offset
free_space_offset = int.from_bytes(
    page_data[4094:4096],
    'big'
)

print('Hex:', hex(free_space_offset))
print('Decimal:', free_space_offset)
print('free_space:', free_space)


























