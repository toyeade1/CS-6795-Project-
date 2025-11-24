def find_first_positive(nums):
    for n in nums:
        if n > 0:
            return n
    return None
