"""
1929. Concatenation of Array - Explanation
"""

from typing import List

class Solution:
    def concatenation(self, arr: List[int]) -> List[int]:
        n = len(arr)
        ans = [0]*(2*n)
        for i, num in enumerate(arr):
            ans[i] = ans[i+n] = num
        return ans

def main() -> None:
    sol = Solution()
    arr = list(map(int, input().split()))
    li = sol.concatenation(arr)
    print(li)

if __name__ == "__main__":
    main()
