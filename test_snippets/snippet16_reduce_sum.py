def reduce_to_sum(nums):
    if not nums:
        return 0
    accumulator = nums[0]
    for i in range(1, len(nums)):
        accumulator = accumulator + nums[i]
    return accumulator
