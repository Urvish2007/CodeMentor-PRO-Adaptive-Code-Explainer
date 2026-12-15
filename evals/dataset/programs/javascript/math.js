const MOD = 1000000007;

function gcd(a, b) {
  while (b !== 0) {
    [a, b] = [b, a % b];
  }
  return a;
}

function powerMod(base, exp, mod) {
  let result = 1n;
  base %= mod;
  while (exp > 0n) {
    if (exp % 2n === 1n) {
      result = (result * base) % mod;
    }
    base = (base * base) % mod;
    exp /= 2n;
  }
  return result;
}

const memo = new Map();

function fib(n) {
  if (n < 2) {
    return n;
  }
  if (!memo.has(n)) {
    memo.set(n, (fib(n - 1) + fib(n - 2)) % MOD);
  }
  return memo.get(n);
}

console.log(gcd(1071, 462), gcd(17, 5), gcd(0, 9));
console.log(powerMod(2n, 10n ** 18n, BigInt(MOD)).toString(), powerMod(7n, 222n, 1000n).toString());
console.log(fib(90), fib(300));
