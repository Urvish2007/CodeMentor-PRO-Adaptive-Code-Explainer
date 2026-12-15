#include <algorithm>
#include <iostream>
#include <vector>
using namespace std;

vector<long long> prefixSums(const vector<int>& nums) {
    vector<long long> out;
    long long total = 0;
    for (int x : nums) {
        total += x;
        out.push_back(total);
    }
    return out;
}

vector<int> runningMax(const vector<int>& nums) {
    int best = nums[0];
    vector<int> result = {best};
    for (size_t i = 1; i < nums.size(); i++) {
        if (nums[i] > best) {
            best = nums[i];
        }
        result.push_back(best);
    }
    return result;
}

int main() {
    vector<int> data;
    for (int i = 0; i < 200000; i++) {
        data.push_back((i * 37) % 1001 - 500);
    }
    vector<long long> sums = prefixSums(data);
    vector<int> peaks = runningMax(data);
    long long maxSum = *max_element(sums.begin(), sums.end());
    long long minSum = *min_element(sums.begin(), sums.end());
    cout << sums.back() << " " << maxSum << " " << minSum << "\n";
    cout << peaks.back() << " " << peaks[100] << " " << peaks[1000] << "\n";
    return 0;
}
