def concatenate_with_comma(strings):
    if not strings:
        return ""
    result = strings[0]
    for s in strings[1:]:
        result = result + "," + s
    return result
