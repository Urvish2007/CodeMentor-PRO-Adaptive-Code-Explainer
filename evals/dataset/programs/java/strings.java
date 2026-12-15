public class Main {
    static boolean isPalindrome(String s) {
        StringBuilder sb = new StringBuilder();
        for (char c : s.toCharArray()) {
            if (Character.isLetterOrDigit(c)) {
                sb.append(Character.toLowerCase(c));
            }
        }
        String cleaned = sb.toString();
        int i = 0;
        int j = cleaned.length() - 1;
        while (i < j) {
            if (cleaned.charAt(i) != cleaned.charAt(j)) {
                return false;
            }
            i++;
            j--;
        }
        return true;
    }

    static int countVowels(String s) {
        int count = 0;
        for (char c : s.toLowerCase().toCharArray()) {
            if ("aeiou".indexOf(c) >= 0) {
                count++;
            }
        }
        return count;
    }

    static String longestWord(String text) {
        String best = "";
        for (String word : text.split("\\s+")) {
            if (word.length() > best.length()) {
                best = word;
            }
        }
        return best;
    }

    public static void main(String[] args) {
        String[] lines = {
            "A man, a plan, a canal: Panama",
            "race a car",
            "No lemon, no melon",
            "Was it a car or a cat I saw?",
        };
        for (String line : lines) {
            System.out.println(isPalindrome(line) + " " + countVowels(line) + " " + longestWord(line));
        }
        String big = "ab".repeat(300000);
        String reversed = new StringBuilder(big).reverse().toString();
        System.out.println(isPalindrome(big + reversed) + " " + countVowels(big));
    }
}
