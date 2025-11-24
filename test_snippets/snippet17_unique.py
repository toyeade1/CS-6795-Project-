def get_unique(items):
    unique = []
    for item in items:
        if item not in unique:
            unique.append(item)
    return unique
