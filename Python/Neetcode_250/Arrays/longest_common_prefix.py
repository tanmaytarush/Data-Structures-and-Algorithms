"""
14. Longest Common Prefix
"""

from typing import List

class Solution:
    def longest_prefix_bf(self, strs: List[str]) -> str:  # O(n*m)
        prefix = strs[0]
        for i in range(1, len(strs)):
            j = 0
            while j < min(len(prefix), len(strs[i])):
                if(prefix[j] != strs[i][j]):
                    break
                j+=1
            prefix = prefix[:j]
        return prefix

    def longest_prefix_opt(self, strs:List[str]) -> str: # O(n*m)
        prefix = ""
        for i in range(len(strs[0])):
            for s in strs:
                if i==len(s) or s[i] != strs[0][i]:
                    return prefix
            prefix += strs[0][i]
        return prefix

def main()->None:
    # li = input().split()           # flower flow flight
    import ast
    li = ast.literal_eval(input()) # ["flower","flow","flight"]
    sol = Solution()
    str1 = sol.longest_prefix_bf(li)
    str2 = sol.longest_prefix_opt(li)
    print(str1)
    print(str2)

if __name__ == "__main__":
    main()
