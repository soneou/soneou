# Adding a lesson

Put a file in this folder and push it. The site rebuilds itself and lists the lesson at
<https://soneou.github.io/soneou/lessons/>. This repository is public, so anything here is public too.

| File | What visitors get |
| :-- | :-- |
| `.md` | A full page with contents, highlighted code, and math |
| `.pdf` | Opens in the browser |
| `.pptx`, `.docx`, `.xlsx`, `.zip` | A download |
| `.ipynb` | Opens in GitHub's notebook viewer |

## Group lessons into a course

Use a folder for each course and start names with a number to set the order:

```text
lessons/
  python-basics/
    01-variables.md
    02-loops.md
    03-exercises.pdf
    images/loop.png
```

This makes a course called "Python basics". Inside a lesson, show the image with `![A loop](images/loop.png)`.

## Write a lesson

Copy `_template.md`, rename it, and edit it. Files and folders that start with `_` are not listed or
built, and neither is a lesson with `draft: true`.

## Preview on your computer

```bash
pip install -r requirements.txt
python build.py --serve
```

Then open <http://localhost:8000>.
