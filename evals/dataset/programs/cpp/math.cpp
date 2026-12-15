#include <iostream>
#include <unordered_map>
using namespace std;

const long long MOD = 1000000007;

long long gcdOf(long long a, long long b) {
    while (b != 0) {
        long long t = a % b;
        a = b;
        b = t;
    }
    return a;
}

long long powerMod(long long base, long long exp, long long mod) {
    long long result = 1;
    base %= mod;
    while (exp > 0) {
        if (exp % 2 == 1) {
            result = result * base % mod;
        }
        base = base * base % mod;
        exp /= 2;
    }
    return result;
}

unordered_map<int, long long> memo;

long long fib(int n) {
    if (n < 2) {
        return n;
    }
    if (memo.find(n) == memo.end()) {
        memo[n] = (fib(n - 1) + fib(n - 2)) % MOD;
    }
    return memo[n];
}

int main() {
    cout << gcdOf(1071, 462) << " " << gcdOf(17, 5) << " " << gcdOf(0, 9) << "\n";
    cout << powerMod(2, 1000000000000000000LL, MOD) << " " << powerMod(7, 222, 1000) << "\n";
    cout << fib(90) << " " << fib(300) << "\n";
    return 0;
}
