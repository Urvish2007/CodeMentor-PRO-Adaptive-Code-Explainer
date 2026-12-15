def prefix_sums(nums):
    out = []
    total = 0
    for x in nums:
        total += x
        out.append(total)
    return out


def running_max(nums):
    best = nums[0]
    result = [best]
    for x in nums[1:]:
        if x > best:
            best = x
        result.append(best)
    return result


data = [(i * 37) % 1001 - 500 for i in range(200000)]
sums = prefix_sums(data)
peaks = running_max(data)
print(sums[-1], max(sums), min(sums))
print(peaks[-1], peaks[100], peaks[1000])
