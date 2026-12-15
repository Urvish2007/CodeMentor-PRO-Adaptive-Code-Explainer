MOD = 1000000007


def gcd(a, b):
    while b:
        a, b = b, a % b
    return a


def power_mod(base, exp, mod):
    result = 1
    base %= mod
    while exp > 0:
        if exp % 2 == 1:
            result = result * base % mod
        base = base * base % mod
        exp //= 2
    return result


memo = {}


def fib(n):
    if n < 2:
        return n
    if n not in memo:
        memo[n] = (fib(n - 1) + fib(n - 2)) % MOD
    return memo[n]


print(gcd(1071, 462), gcd(17, 5), gcd(0, 9))
print(power_mod(2, 10**18, MOD), power_mod(7, 222, 1000))
print(fib(90), fib(300))
