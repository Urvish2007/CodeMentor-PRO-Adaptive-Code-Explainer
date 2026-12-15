def is_palindrome(s):
    cleaned = [c.lower() for c in s if c.isalnum()]
    i, j = 0, len(cleaned) - 1
    while i < j:
        if cleaned[i] != cleaned[j]:
            return False
        i += 1
        j -= 1
    return True


def count_vowels(s):
    return sum(1 for c in s.lower() if c in "aeiou")


def longest_word(text):
    best = ""
    for word in text.split():
        if len(word) > len(best):
            best = word
    return best


lines = [
    "A man, a plan, a canal: Panama",
    "race a car",
    "No lemon, no melon",
    "Was it a car or a cat I saw?",
]
for line in lines:
    print(is_palindrome(line), count_vowels(line), longest_word(line))

big = "ab" * 300000
print(is_palindrome(big + big[::-1]), count_vowels(big))
