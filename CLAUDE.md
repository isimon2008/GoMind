# GoMind

GoMind (围棋) is a website that teaches Go. This is the owner's own project: they direct and review, and Claude writes the code.

- **Who it is for:** mainly complete beginners, who get short interactive lessons. Experienced players pick their level, then solve 死活题 (life-and-death problems), learn joseki, review famous pro games, and play KataGo or a friend. The owner is a 4-dan player and uses the 死活题 trainer to relax.
- **History and plans:** `PLAN.md`. Read it at the start of every session.

## Platform and Stack

- **Backend:** Python 3.12 and FastAPI in `gomind/`. It holds the rules, problems, lessons, accounts and answer checking.
- **Frontend:** plain HTML, CSS and JavaScript in `gomind/static/`, with no build step.
- **Data:** SQLite in `instance/gomind.db` (real accounts, not in git).
- **AI:** KataGo in `.katago-env/` with its networks in `katago-models/` (not in git).
- **Question robot:** Claude API, with the key in `.env` (not in git). `.env.example` shows what is needed.

`README.md` has the install steps and the project layout.

## Run and Test

```bash
tools/share.sh                                  # the site and its public link (tools/ is not in git)
.venv/bin/uvicorn gomind.main:app --reload --reload-include "*.json" --port 8000   # only on this computer
.venv/bin/python -m pytest -q                   # unit tests
.venv/bin/python -m pytest -q -m browser        # browser tests, about 3.5 minutes; needs Chrome
```

After adding Chinese text, run `.venv/bin/python scripts/make_heading_font.py`, so the brush font has every character.

## Conventions

- **English and Chinese:** every text needs both. Server text is in `gomind/translations.py`, page text in `gomind/static/i18n.js`. The English site shows no Chinese except the language button.
- **Look:** plain paper backgrounds, drawn ink icons instead of emoji (the pet page keeps its emoji), and a brush font for Chinese headings only. Preview a visual change in `design/` before putting it on the site.
- **Tests never touch the real database.** They use temporary ones.
- **Assets and Go content:** check the licence before adding a font, sound, picture, problem or game record, and credit it in `README.md`.
- **Code:** descriptive names, no dead code, comments that explain why. A bug fix gets a test that would have caught it.

## Working Together

- **Say what done looks like first.** The owner describes what they will do in the app and what they expect to see, instead of listing steps. If a request arrives without that, ask for it.
- **After building:** check it yourself, then name one quick action for the owner to try. A feature is done when they have tried it.
- **After an important feature:** explain in simple terms how it works, then ask one question to check their understanding. They may not answer, and that is fine.
- **Choices the owner did not ask for:** say them in a sentence, so they can be overruled.
- **End every response with the website addresses:** https://legwarmer-sizzling-untimely.ngrok-free.dev (works while `tools/share.sh` or ngrok is running) and http://localhost:8000. Check first that they answer, and say so if one is down.

## Permission

Reading and changing the code, fixing bugs, improving existing features, running tests, and adding properly licensed problems, joseki and famous games need no permission. Ask before:

- reading private user data or changing the real database
- deleting important files
- publishing a major update, or making the GitHub repository public

## Saving

- Run the tests before a commit. Commit and push when the owner says "save it".
- Never commit `.env`, keys, tokens, `instance/` or `ai-logs/`. Never force-push, rewrite history or delete branches.
- **Keep `PLAN.md` current:** what works (Done), what is next (Next), each important choice with its reason (Decisions), and bugs that took real effort (Problems). Keep entries short and dated, and don't invent reasons.
