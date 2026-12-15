#include <cctype>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
using namespace std;

bool isPalindrome(const string& s) {
    string cleaned;
    for (char c : s) {
        if (isalnum((unsigned char)c)) {
            cleaned += (char)tolower((unsigned char)c);
        }
    }
    int i = 0;
    int j = (int)cleaned.size() - 1;
    while (i < j) {
        if (cleaned[i] != cleaned[j]) {
            return false;
        }
        i++;
        j--;
    }
    return true;
}

int countVowels(const string& s) {
    int count = 0;
    for (char c : s) {
        char lower = (char)tolower((unsigned char)c);
        if (string("aeiou").find(lower) != string::npos) {
            count++;
        }
    }
    return count;
}

string longestWord(const string& text) {
    stringstream ss(text);
    string word;
    string best = "";
    while (ss >> word) {
        if (word.size() > best.size()) {
            best = word;
        }
    }
    return best;
}

int main() {
    vector<string> lines = {
        "A man, a plan, a canal: Panama",
        "race a car",
        "No lemon, no melon",
        "Was it a car or a cat I saw?",
    };
    for (const string& line : lines) {
        cout << (isPalindrome(line) ? "true" : "false") << " " << countVowels(line) << " " << longestWord(line) << "\n";
    }
    string big;
    for (int k = 0; k < 300000; k++) {
        big += "ab";
    }
    string reversed(big.rbegin(), big.rend());
    cout << (isPalindrome(big + reversed) ? "true" : "false") << " " << countVowels(big) << "\n";
    return 0;
}
