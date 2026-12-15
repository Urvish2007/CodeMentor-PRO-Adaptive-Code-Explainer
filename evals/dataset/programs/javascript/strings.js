function isPalindrome(s) {
  const cleaned = [];
  for (const c of s) {
    if (/[a-z0-9]/i.test(c)) {
      cleaned.push(c.toLowerCase());
    }
  }
  let i = 0;
  let j = cleaned.length - 1;
  while (i < j) {
    if (cleaned[i] !== cleaned[j]) {
      return false;
    }
    i++;
    j--;
  }
  return true;
}

function countVowels(s) {
  let count = 0;
  for (const c of s.toLowerCase()) {
    if ("aeiou".includes(c)) {
      count++;
    }
  }
  return count;
}

function longestWord(text) {
  let best = "";
  for (const word of text.split(/\s+/)) {
    if (word.length > best.length) {
      best = word;
    }
  }
  return best;
}

const lines = [
  "A man, a plan, a canal: Panama",
  "race a car",
  "No lemon, no melon",
  "Was it a car or a cat I saw?",
];
for (const line of lines) {
  console.log(isPalindrome(line), countVowels(line), longestWord(line));
}

const big = "ab".repeat(300000);
const reversed = big.split("").reverse().join("");
console.log(isPalindrome(big + reversed), countVowels(big));
