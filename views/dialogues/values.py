def parse_numeric_value(value, parameter_type):
    value = value.strip()

    if not value or value == "-":
        return None

    try:
        if parameter_type == "integer":
            return max(0, int(value))

        elif parameter_type == "number":
            return max(0.0, float(value))

    except ValueError:
        return None

    return None


def short_value(value, limit=180):
    result = repr(value)

    if len(result) > limit:
        return result[:limit - 3] + "..."

    return result