# Monk

Convert saved Canvas (Instructure) quiz results pages into Anki-importable flash cards.

## Usage

Save the quiz results page in your browser with **Save Page As → Web Page, Complete**, then:

```sh
uv run monk.py week9-quiz.html            # writes week9-quiz.tsv
uv run monk.py w1.html w2.html -o all.tsv # multiple quizzes, one file
```

Each card's front is the question text plus its options; the back is the correct
answer (the selected answer, when the question scored full points). Questions that
lost points are flagged `UNKNOWN — review manually`, since Canvas suppresses correct
answers on these pages. A third column tags each card with the quiz title.

**Anki import:** File → Import, enable "Allow HTML in fields", map fields to
Front / Back / Tags.

## TODO
- Literally remake the whole project--escpecially `canvas.py`.
    - The project was vibed up on a whim because I need to properly study. I'm interested though
      so it's likely that I'll go back and fix this properly at some point
