def binary_search(arr, target):
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if arr[mid] == target:
            return mid
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


arr = list(range(0, 3000000, 3))
queries = [0, 3, 2999997, 1500000, 7, 2999998, 123456]
for q in queries:
    print(q, binary_search(arr, q))
