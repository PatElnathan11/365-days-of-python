Write a standalone, practical Python CLI utility using argparse and the Python standard library only.

Hard rules:

- Strictly ASCII characters only. No emojis, icons, box-drawing characters, or fancy dashes.
- Treat this as a real independent tool. Never write "Day", "DAY-", "365-day", or challenge numbers anywhere in titles, CLI descriptions, comments, or output.
- Do not build flashy ASCII banners (no repeated === or --- header blocks).
- Keep code modular, flat, readable, and DRY. Avoid unnecessary abstractions, over-engineered classes, or filler comments explaining obvious lines.
- Include brief docstrings only where they clarify non-obvious behavior.
- Always implement argparse with clean --help output and an if **name** == "**main**": guard. Do not block on input() by default.
- Return raw JSON only with keys: "title", "category", "summary", "code", "readme".
