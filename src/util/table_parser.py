def parse_tabular_data(table_data: str, required_headers=(), *, required_header_sets=()) -> list[dict]:
    if not isinstance(table_data, str) or not table_data.strip():
        raise ValueError("表格内容为空或不是文本")

    lines = table_data.splitlines()
    headers = lines[0].rstrip('\t').split('\t')
    header_names = set(headers)
    if not all(headers) or len(header_names) != len(headers):
        raise ValueError("表格表头包含空字段或重复字段")
    missing_headers = [header for header in required_headers if header not in header_names]
    if missing_headers:
        raise ValueError(f"表格缺少必要字段: {', '.join(missing_headers)}")
    if required_header_sets and not any(header_names.issuperset(fields) for fields in required_header_sets):
        raise ValueError("表格缺少受支持的字段组合")

    rows = []
    for line_number, line in enumerate(lines[1:], start=2):
        if not line.strip():
            continue
        values = line.split('\t')
        while len(values) > len(headers) and values[-1] == '':
            values.pop()
        if len(values) != len(headers):
            raise ValueError(f"表格第{line_number}行列数与表头不一致")
        rows.append(dict(zip(headers, values)))
    return rows
