function prefixSums(nums) {
  const out = [];
  let total = 0;
  for (const x of nums) {
    total += x;
    out.push(total);
  }
  return out;
}

function runningMax(nums) {
  let best = nums[0];
  const result = [best];
  for (let i = 1; i < nums.length; i++) {
    if (nums[i] > best) {
      best = nums[i];
    }
    result.push(best);
  }
  return result;
}

const data = [];
for (let i = 0; i < 200000; i++) {
  data.push(((i * 37) % 1001) - 500);
}
const sums = prefixSums(data);
const peaks = runningMax(data);
const maxSum = sums.reduce((a, b) => Math.max(a, b));
const minSum = sums.reduce((a, b) => Math.min(a, b));
console.log(sums[sums.length - 1], maxSum, minSum);
console.log(peaks[peaks.length - 1], peaks[100], peaks[1000]);
