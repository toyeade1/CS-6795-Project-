def index_value_pairs(items):
    result = []
    index = 0
    for item in items:
        result.append((index, item))
        index += 1
    return result
