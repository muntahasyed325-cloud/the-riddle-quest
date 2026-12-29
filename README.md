# The Riddle Quest
A magical world has lost its magic. Solve riddles in six worlds to restore it.

## Objectives
Build a game whose logic is written in Python, using Programming Fundamentals concepts.

## Technologies
Python 3.9+, Flask, Jinja2, HTML, CSS, vanilla JavaScript, JSON. Art is SVG, emoji and CSS; sound is generated with the Web Audio API.

## Features
Six worlds, 30 riddles, hints, scoring, stars, keys, achievements, difficulty levels, dashboard, settings, animations, music and sound effects.

## Folders
- `app.py`: Python backend
- `game_data.json`: worlds and riddles (question, answers, hint, explanation, rating)
- `data/progress.json`: saved players (created automatically)
- `templates/`: pages
- `static/`: css, js, images
- `test_game.py`: automatic test

## Install and run
    cd riddle_quest
    pip install -r requirements.txt
    python app.py
Open http://127.0.0.1:5000 in a browser. Test with `python test_game.py`.
Google Fonts or internet are not needed after installation.

## How to play
Create a player, open World 1, type answers. A right answer earns 100 points (after a hint: Easy 80, Normal 60, Hard 40). Finishing a world gives 200 bonus points (+100 with no wrong answers), a key, up to 3 stars and opens the next world.

## How the backend works
Each request comes to a Flask route. The session remembers who is playing. `play()` compares the cleaned answer with the accepted answers, updates the score and saves it to JSON. The browser never sends a score.

## Known limits
Local, single-computer project. Art is simple. Audio starts after the first click or key press.
