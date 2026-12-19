"""
Greatest common divisor
"""


class Solution:
    def greatest_common_divisor(self, n: int, m: int) -> int:
        if m == n:
            return n
        while m!=n:
            if m > n:
                m = m - n
            else:
                n = n - m
        return m


def main() -> None:
    n = int(input())
    m = int(input())
    sol = Solution()
    res = sol.greatest_common_divisor(n, m)
    print(res)


if __name__ == "__main__":
    main()
