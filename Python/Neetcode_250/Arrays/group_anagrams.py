"""
49. Group Anagrams
"""
from typing import List


class Solution:
    def groupAnagrams(self, strs: List[str]) -> List[List[str]]:
        res = {}
        for s in strs:
            sortedS = ''.join(sorted(s))
            if sortedS not in res:
                res[sortedS] = []
            res[sortedS].append(s)
        return list(res.values())


def main() -> None:
    sol = Solution()
    strs = input("Enter words separated by spaces : ").split()
    print(sol.groupAnagrams(strs))


if __name__ == "__main__":
    main()
