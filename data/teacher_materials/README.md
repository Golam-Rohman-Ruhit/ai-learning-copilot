# Teacher Materials — How to Add Materials

This folder is the entry point for teacher-provided course materials (textbooks,
slides, cases). Files here are NOT committed to git (see .gitignore) — they stay
local to protect course-material copyright.

## Adding materials

1. Drop the files (PDF / DOCX / PPTX / MD / TXT) into this folder (subfolders OK).
2. Create or extend `manifest.json` in THIS folder with one entry per resource:

```json
[
  {
    "file": "slides/chapter1_intro.pptx",
    "title": "Chapter 1: Introduction to Atmospheric Science",
    "discipline": "meteorology-geoscience",
    "level": "foundation",
    "knowledge_points": ["atmosphere-basics"],
    "resource_type": "lecture",
    "source": "Teacher-provided slides (course name, year)",
    "case": false
  }
]
```

Allowed values:
- `discipline`: any key in `data/tag_dictionary.yaml` (add new disciplines there for the 4-group extension)
- `level`: `foundation` | `intermediate` | `advanced`
- `knowledge_points`: non-empty list from the tag dictionary
- `resource_type`: `textbook` | `lecture` | `case` | `notes`
- `case`: `true` marks a case task

3. Re-run the seed (new entries are added; existing titles are skipped):

```
python scripts/seed_kb.py
```

4. New resources are created with status `approved` by the seed script for
teacher-supplied batches; single-file additions can alternatively go through the
Teacher UI (upload → review → approve), which is the normal classroom path.
