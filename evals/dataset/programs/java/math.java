import java.util.HashMap;
import java.util.Map;

public class Main {
    static final long MOD = 1000000007L;
    static Map<Integer, Long> memo = new HashMap<>();

    static long gcd(long a, long b) {
        while (b != 0) {
            long t = a % b;
            a = b;
            b = t;
        }
        return a;
    }

    static long powerMod(long base, long exp, long mod) {
        long result = 1;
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

    static long fib(int n) {
        if (n < 2) {
            return n;
        }
        if (!memo.containsKey(n)) {
            memo.put(n, (fib(n - 1) + fib(n - 2)) % MOD);
        }
        return memo.get(n);
    }

    public static void main(String[] args) {
        System.out.println(gcd(1071, 462) + " " + gcd(17, 5) + " " + gcd(0, 9));
        System.out.println(powerMod(2, 1000000000000000000L, MOD) + " " + powerMod(7, 222, 1000));
        System.out.println(fib(90) + " " + fib(300));
    }
}
