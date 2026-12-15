# GoMind 围棋

A website that teaches Go, in English and Chinese. New players learn the rules through short interactive lessons. Experienced players pick their level, then solve 死活题 (life-and-death problems), learn joseki, replay famous professional games, and play an AI or a friend.

Built by directing Claude Code, which wrote the code.

## Install

Needs Python 3.12 or newer.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Install KataGo (for the AI opponent, optional)

The lessons and 死活题 work without it. KataGo runs on the processor (no graphics card needed). On a Mac with conda (Homebrew's `brew install katago` also works):

```bash
conda create -y -p ./.katago-env -c conda-forge --override-channels bzip2 libcxx libzip libzlib openssl
conda create -y -p ./katago-download -c conda-forge --override-channels --download-only katago=1.16.4
```

The conda-forge KataGo 1.16.4 package for macOS contains a broken link to a build-only file, so `conda install katago` fails. The program itself works: copy `bin/katago` from the downloaded package in conda's package cache (`conda info` shows where) into `.katago-env/bin/`, then check it with `.katago-env/bin/katago version`.

Then download KataGo's human-like network (about 100 MB) into `katago-models/`:

```bash
mkdir -p katago-models
curl -L -o katago-models/b18c384nbt-humanv0.bin.gz https://github.com/lightvector/KataGo/releases/download/v1.15.0/b18c384nbt-humanv0.bin.gz
```

For game review (win rates and best moves), also download KataGo's standard network (about 98 MB):

```bash
curl -L -o katago-models/kata1-b18c384nbt-s9996604416-d4316597426.bin.gz https://media.katagotraining.org/uploaded/networks/models/kata1/kata1-b18c384nbt-s9996604416-d4316597426.bin.gz
```

Settings are in `gomind/katago/gtp_human.cfg` (opponent) and `gomind/katago/analysis.cfg` (review). The AI plays like a human of the player's level (KataGo's `humanSLProfile`, for example `rank_5k`).

## Run

```bash
.venv/bin/uvicorn gomind.main:app --reload --reload-include "*.json"
```

Then open http://localhost:8000.

## Languages

The site is in English and Chinese (中文); the button at the top switches between them. Text from the server is translated in `gomind/translations.py` (keys are the English text), and text on the page in `gomind/static/i18n.js`. The tests check that every English text has a Chinese version.

## Question robot (optional)

The 🤖 button in the corner answers beginners' Go questions using Claude (it is hidden on the friend game pages). It needs an Anthropic API key from https://console.anthropic.com. Put it in a file named `.env` in the project folder (git ignores this file, so the key is never committed):

```
ANTHROPIC_API_KEY=your-key-here
```

Then restart the server. Without a key, the robot says it isn't set up yet. Each visitor can ask 20 questions an hour.

## Accounts

Players can register and log in to save solved 死活题, finished lessons, and games against the AI. Data is stored in a SQLite file, `instance/gomind.db` (created automatically, not committed). Passwords are stored only as salted scrypt hashes.

- `GOMIND_DATABASE`: use a different database file.
- `GOMIND_SECURE_COOKIES=1`: send the login cookie only over HTTPS (turn on when the site is hosted).

## Test

Unit and regression tests (about 15 seconds):

```bash
.venv/bin/python -m pytest
```

Browser interaction tests: a real Chrome with no window clicks through the site, using its own server and a throwaway database (about 3.5 minutes). They need Google Chrome and Playwright:

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -m browser
```

## Project layout

- `gomind/rules.py`: Go rules (liberties, captures, illegal moves)
- `gomind/lessons.py`: beginner lessons and answer checking
- `gomind/joseki.py`: 定式 (joseki): names, levels, and why each move is played; moves from `gomind/data/joseki_lines.json`
- `scripts/generate_joseki.py`: checks every joseki move against KataGo (each within 2 points of its best local move) and saves the lines
- `gomind/techniques.py`: positions for the Techniques course (proven by the solver) and the live help: a group's life status and eye space
- `gomind/problems.py`: 死活题 categories, rule introductions, and answer checking
- `gomind/solver.py`: reads out every variation to prove a problem's answer
- `scripts/make_icons.py`: draws the home-screen icons in `gomind/static/icons/`
- `scripts/make_heading_font.py`: cuts the Ma Shan Zheng brush font down to GoMind's Chinese characters (`gomind/static/fonts/`); run it after adding Chinese text
- `gomind/data/problems.json`: the generated problems (9级–4级)
- `gomind/data/classical.json`: classical problems (3级–9段)
- `gomind/sgf.py`: reads SGF problem files
- `scripts/generate_problems.py`: makes the generated problems
- `scripts/import_classical.py`: turns the classical SGF collections into problems
- `gomind/main.py`: the web server (FastAPI)
- `gomind/static/`: the web page and the JavaScript that draws the board
- `gomind/accounts.py`: accounts, logins, and saved progress (SQLite)
- `gomind/engine.py`: KataGo: the opponent (human-like network) and game review (standard network)
- `gomind/translations.py`, `gomind/static/i18n.js`: Chinese translations
- `tests/`: automated tests

## Making the 死活题

```bash
.venv/bin/python -m scripts.generate_problems
```

The generator builds candidate positions for each type (capture, escape, ladder, net, snapback, false eye, eye-shape vital point, capturing race), and the solver keeps only the ones with exactly one correct first move where Black loses without playing. Rotated, mirrored, shifted, or color-swapped copies are dropped. `LEVEL_QUOTAS` in the script sets how many of each type every level gets. The output is saved to `gomind/data/problems.json`. These fill 9级–4级.

3级 and above come from classical collections:

```bash
.venv/bin/python -m scripts.import_classical
```

This reads the SGF files in `gomind/data/classical/` and writes `gomind/data/classical.json`: the hardest 30 problems of 棋经众妙 for 3级–1级, and 90 problems of 玄玄棋经, spread from easier to harder, for 1段–9段.

### Credits

The classical problems come from 棋经众妙 (Gokyo Shumyo, 1812) and 玄玄棋经 (Xuanxuan Qijing, 1349). The SGF files were downloaded from [u-go.net/classic](https://www.u-go.net/classic/), which made them from the Flygo website (flygo.net) with its permission; the 玄玄棋经 file was put into SGF by Jean-Pierre Vesinet.

## Deploy

Not hosted yet; see PLAN.md.

## License

GoMind is under the MIT License (see `LICENSE`): anyone may use, study, change and share it, as long as the copyright notice stays with it. The license covers GoMind's own code and content. The parts that came from elsewhere keep their own terms: the Python packages in `requirements.txt` (MIT, BSD and Apache licenses), KataGo and its networks (downloaded separately), the classical problem files credited above, and the Ma Shan Zheng font for Chinese headings (SIL Open Font License 1.1, `gomind/static/fonts/OFL.txt`).
