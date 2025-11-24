def max_value(nums):
    if not nums:
        return None
    current_max = nums[0]
    for n in nums:
        if n > current_max:
            current_max = n
    return current_max
