"""
242. Valid Anagram - Explanation
"""

class Solution:
    def anagram_bf(self, s: str, t: str) -> bool:
        if(len(s) != len(t)):
            return False
        return sorted(s) == sorted(t)

    def anagram_map(self, s: str, t: str) -> bool:
        s_count = {}
        t_count = {}
        n = len(s)
        m = len(t)
        if(n != m):
            return False
        for i in range(n):
            s_count[s[i]] = 1 + s_count.get(s[i], 0)
            t_count[t[i]] = 1 + t_count.get(t[i], 0)
        return s_count == t_count

def main() -> None:
    sol = Solution()
    s = input("Enter string 1 : ")
    t = input("Enter string 2 : ")
    is_anagram_bf = sol.anagram_bf(s, t)
    is_anagram_better = sol.anagram_map(s, t)
    print(is_anagram_bf, " ", is_anagram_better)

if __name__ == "__main__":
    main()
