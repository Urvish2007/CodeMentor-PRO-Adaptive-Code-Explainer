#include <iostream>
#include <vector>
using namespace std;

int binarySearch(const vector<int>& arr, int target) {
    int lo = 0;
    int hi = (int)arr.size() - 1;
    while (lo <= hi) {
        int mid = lo + (hi - lo) / 2;
        if (arr.at(mid) == target) {
            return mid;
        }
        if (arr.at(mid) < target) {
            lo = mid + 1;
        } else {
            hi = mid - 1;
        }
    }
    return -1;
}

int main() {
    vector<int> arr;
    for (int v = 0; v < 3000000; v += 3) {
        arr.push_back(v);
    }
    int queries[] = {0, 3, 2999997, 1500000, 7, 2999998, 123456};
    for (int q : queries) {
        cout << q << " " << binarySearch(arr, q) << "\n";
    }
    return 0;
}
