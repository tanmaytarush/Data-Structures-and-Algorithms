"""
217. Contains Duplicate
"""

from typing import List

class Solution:
    def duplicate_bf(self, nums: List[int]) -> bool:
        n = len(nums)
        for i in range(n):
            for j in range(i+1, n):
                if(nums[i] == nums[j]):
                    return True
        return False

    def duplicate_better(self, nums: List[int]) -> bool:
        n = len(nums)
        is_present = False
        uniques = set()
        for i in range(n):
            if(nums[i] in uniques):
                is_present = True
            uniques.add(nums[i])
        return is_present

def main()->None:
    sol = Solution()
    nums = list(map(int, input().split()))
    duplicate_bf = sol.duplicate_bf(nums)
    duplicate_better = sol.duplicate_better(nums)
    print(duplicate_bf, " ", duplicate_better)

if __name__ == "__main__":
    main()
