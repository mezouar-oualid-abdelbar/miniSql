import re

TOKEN = r"""'[^']*'|"[^"]*"|!=|>=|<=|[=<>(),;*]|[^\s=<>!(),;*'"]+"""


def parse(text):
    tokens = [t for t in re.findall(TOKEN, text) if t != ";"]
    words = [t.lower() for t in tokens]  # only for finding keywords
    query = {}

    if words[0] == "insert":
        # insert into Table [(col, col)] values (v, v)
        if words[1] != "into":
            raise ValueError("expected INTO")
        values_at = words.index("values")

        query["operation"] = "INSERT"
        query["table"] = tokens[2]
        query["columns"] = [t for t in tokens[3:values_at] if t not in "(),"]
        query["values"] = [t for t in tokens[values_at + 1:] if t not in ("(", ")", ",")]

    elif words[0] == "select":
        # select col, col from Table [where col op value [and ...]]
        from_at = words.index("from")

        query["operation"] = "SELECT"
        query["table"] = tokens[from_at + 1]
        query["columns"] = [t for t in tokens[1:from_at] if t != ","]
        query["condition"] = []

        rest = tokens[from_at + 2:]
        if rest:
            if rest[0].lower() != "where":
                raise ValueError("expected WHERE")
            while True:
                part, rest = rest[1:4], rest[4:]  # rest[0] is where / and
                if len(part) != 3:
                    raise ValueError("incomplete condition")
                query["condition"].append(tuple(part))
                if not rest:
                    break
                if rest[0].lower() != "and":
                    raise ValueError("expected AND")

    else:
        raise ValueError("unknown command")

    return query


while True:
    try:
        text = input("minisql> ").strip()
    except (EOFError, KeyboardInterrupt):
        break

    if not text:
        continue
    if text.lower() == "exit":
        break

    try:
        print(parse(text))
    except (ValueError, IndexError) as error:
        print("Invalid query:", error)