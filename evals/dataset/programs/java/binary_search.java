public class Main {
    static int binarySearch(int[] arr, int target) {
        int lo = 0;
        int hi = arr.length - 1;
        while (lo <= hi) {
            int mid = lo + (hi - lo) / 2;
            if (arr[mid] == target) {
                return mid;
            }
            if (arr[mid] < target) {
                lo = mid + 1;
            } else {
                hi = mid - 1;
            }
        }
        return -1;
    }

    public static void main(String[] args) {
        int[] arr = new int[1000000];
        for (int k = 0; k < arr.length; k++) {
            arr[k] = k * 3;
        }
        int[] queries = {0, 3, 2999997, 1500000, 7, 2999998, 123456};
        for (int q : queries) {
            System.out.println(q + " " + binarySearch(arr, q));
        }
    }
}
