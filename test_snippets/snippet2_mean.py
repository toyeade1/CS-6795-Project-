def average(nums):
    s = 0
    for n in nums:
        s += n
    if len(nums) == 0:
        return 0
    return s / len(nums)
