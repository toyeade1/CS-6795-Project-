def any_positive(nums):
    found = False
    for n in nums:
        if n > 0:
            found = True
    return found
