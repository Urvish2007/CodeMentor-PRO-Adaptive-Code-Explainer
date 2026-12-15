public class Main {
    static long[] prefixSums(int[] nums) {
        long[] out = new long[nums.length];
        long total = 0;
        for (int i = 0; i < nums.length; i++) {
            total += nums[i];
            out[i] = total;
        }
        return out;
    }

    static int[] runningMax(int[] nums) {
        int[] result = new int[nums.length];
        int best = nums[0];
        result[0] = best;
        for (int i = 1; i < nums.length; i++) {
            if (nums[i] > best) {
                best = nums[i];
            }
            result[i] = best;
        }
        return result;
    }

    public static void main(String[] args) {
        int n = 200000;
        int[] data = new int[n];
        for (int i = 0; i < n; i++) {
            data[i] = (i * 37) % 1001 - 500;
        }
        long[] sums = prefixSums(data);
        int[] peaks = runningMax(data);
        long maxSum = Long.MIN_VALUE;
        long minSum = Long.MAX_VALUE;
        for (long s : sums) {
            maxSum = Math.max(maxSum, s);
            minSum = Math.min(minSum, s);
        }
        System.out.println(sums[n - 1] + " " + maxSum + " " + minSum);
        System.out.println(peaks[n - 1] + " " + peaks[100] + " " + peaks[1000]);
    }
}
