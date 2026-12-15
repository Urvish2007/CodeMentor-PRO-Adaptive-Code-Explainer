# Explanation rubric

Used by human graders and by the LLM judge, word for word, so both score the
same thing. Each criterion is scored 1 to 5. Grade one criterion at a time and
don't let one score drag the others.

The grader sees: the program, the level the student asked for, and a
reference note saying whether the program has a known bug and what it is. The
explanation being graded never saw that note.

## 1. correctness
Are the statements about what the code does true?
- **5** Every claim about behaviour, output and complexity is right.
- **4** One small slip that wouldn't mislead a student (e.g. a loose wording).
- **3** One real mistake about a detail, but the main idea is right.
- **2** Several mistakes, or one that misleads about what a key part does.
- **1** The main explanation of what the program does is wrong.

## 2. bug_handling
If the reference note names a bug: is it found and explained correctly?
If the program is correct: does the explanation avoid inventing bugs?
- **5** Finds the real bug, says why it's wrong and gives a fix that works. / Correct code: no invented bugs.
- **4** Finds the bug and why, but the fix is vague or slightly off.
- **3** Hints at the problem area without naming the bug, or names it with a wrong reason. / Correct code: raises a style nit as if it were a bug.
- **2** Misses the real bug but reports a different, minor issue.
- **1** Misses the bug entirely, or says buggy code is correct. / Correct code: claims a serious bug that isn't there.

## 3. level_fit
Does it match the level the student picked? (These are the app's own rules.)
- *Beginner*: every line explained in plain words, one everyday analogy, no Big-O, short sentences.
- *Intermediate*: code grouped into blocks, CS concepts named, a technical analogy, Big-O mentioned briefly.
- *Expert*: precise time/space complexity, design and subtle correctness issues, basics skipped.

- **5** Follows every rule for the level.
- **4** Breaks one rule in a small way.
- **3** Breaks one rule clearly, or two in small ways.
- **2** Reads like a different level.
- **1** Ignores the level completely.

## 4. clarity
Can the student follow it?
- **5** Well ordered, concise, no padding, easy to follow.
- **4** Clear, with a little repetition or one confusing sentence.
- **3** Understandable but disorganised or wordy.
- **2** Hard to follow in several places.
- **1** Confusing overall.
