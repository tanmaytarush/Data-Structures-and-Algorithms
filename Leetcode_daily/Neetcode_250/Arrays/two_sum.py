"""
1. Two Sum
"""

from typing import List

class Solution:
    def two_sum_bf(self, nums: List[int], target: int) -> List:
        n = len(nums)
        for i in range(n):
            for j in range(i+1, n):
                if(nums[i] + nums[j] == target):
                    return [i, j]
        return []

    def two_sum_sorting(self, nums: List[int], target:int) -> List:
        n = len(nums)
        arr = []
        for i, num in enumerate(nums):
            arr.append([num, i])
        arr.sort()
        i = 0
        j = n-1
        while(i<j):
            curr = arr[i][0] + arr[j][0]
            if(curr == target):
                return [min(arr[i][1], arr[j][1]), max(arr[i][1], arr[j][1])]
            elif(curr < target):
                i += 1
            else:
                j -= 1
        return []

    def TS_two_pass(self, nums: List[int], target: int) -> List:
        hashmap = {}
        for i, n in enumerate(nums):
            hashmap[n] = i
        for i, n in enumerate(nums):
            diff = target - n
            if(diff in hashmap and hashmap[diff] != i):
                return [i, hashmap[diff]]
        return []

    def TS_single_pass(self, nums: List[int], target: int) -> List:
        hashmap = {}
        for i, num in enumerate(nums):
            diff = target - num
            if(diff in hashmap):
                return [i, hashmap[diff]]
            hashmap[num] = i
        return []

def main() -> None:
    sol = Solution()
    nums = list(map(int, input().split()))
    target = int(input())
    li1 = sol.two_sum_bf(nums, target)
    li2 = sol.two_sum_sorting(nums, target)
    li3 = sol.TS_two_pass(nums, target)
    li4 = sol.TS_single_pass(nums, target)
    print(li1)
    print(li2)
    print(li3)
    print(li4)

if __name__ == "__main__":
    main()
