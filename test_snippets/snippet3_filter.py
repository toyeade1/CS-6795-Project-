def positive_only(nums):
    result = []
    for n in nums:
        if n > 0:
            result.append(n)
    return result
