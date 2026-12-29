# Project Documentation: The Riddle Quest

## 1. Introduction
A browser-based riddle adventure game with a Python Flask backend.

## 2. Problem statement
Simple quiz programs are not engaging and give little sense of progress.

## 3. Proposed solution
A story game with six worlds, rewards, hints and saved progress that makes logical thinking practice enjoyable.

## 4. Objectives
- Apply Programming Fundamentals concepts in a complete program.
- Practise input validation and file handling.
- Provide a clear and friendly interface.

## 5. Scope
Single-player, local use. No online accounts or multiplayer.

## 6. Hardware requirements
Any computer with 4 GB RAM, speakers or headphones optional.

## 7. Software requirements
Windows, macOS or Linux; Python 3.9 or newer; Flask 3; a modern browser.

## 8. Functional requirements
Create a player; lock and unlock worlds; check answers; give hints; calculate score, stars and achievements; save and reset progress; control sound.

## 9. Non-functional requirements
Easy to use, responsive on small screens, safe input handling (CSRF token, server-side scoring), readable code, reduced-motion support.

## 10. System workflow
Start -> Player setup -> Map -> Level -> Answer or hint -> (wrong: retry) / (right: next riddle) -> Level reward -> Next world -> Victory.

## 11. Programming concepts used
| Concept | Example in app.py |
|---|---|
| Variables, data types | score (int), name (str), perfect (bool) |
| If-elif-else | get_rank() |
| For loop | get_achievements() |
| While loop | clean() |
| Functions, parameters, return | is_unlocked(), clean() |
| Lists, dictionaries | AVATARS, HINT_POINTS, player |
| String operations | clean() |
| Random module | random.choice(PRAISE) |
| JSON and files | load_all(), save_player() |
| Exception handling | load_all() |
| Modular programming | logic, data, pages kept in separate files |

## 12. Conclusion
The project combines core programming concepts into a complete game. Future work: more riddles, richer art and an online leaderboard.
