import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from validator import BANNED_DAY_PATTERN, smoke_test_cli, validate_code

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
ROADMAP_PATH = SCRIPTS_DIR / "roadmap.json"
PROMPT_RULES_PATH = SCRIPTS_DIR / "prompt_rules.md"
ROOT_README_PATH = REPO_ROOT / "README.md"

TRACKER_MARKER = "<!-- TRACKER_END -->"
REQUIRED_KEYS = ("title", "category", "summary", "code", "readme")
MAX_ATTEMPTS = 3


def get_next_day_number(repo_root: Path) -> int:
    pattern = re.compile(r"^day-(\d+)(?:-|$)", re.IGNORECASE)
    numbers = [
        int(match.group(1))
        for entry in repo_root.iterdir()
        if entry.is_dir() and (match := pattern.match(entry.name))
    ]
    return max(numbers, default=0) + 1


def load_roadmap(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_roadmap(path: Path, roadmap: list[dict]) -> None:
    path.write_text(json.dumps(roadmap, indent=2) + "\n", encoding="utf-8")


def find_next_topic(roadmap: list[dict]) -> dict | None:
    for item in roadmap:
        if item.get("status") == "pending":
            return item
    return None


def strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def call_gemini(api_key: str, model: str, system_prompt: str, user_prompt: str) -> str:
    url = f"[https://generativelanguage.googleapis.com/v1beta/models/](https://generativelanguage.googleapis.com/v1beta/models/){model}:generateContent"
    body = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.4,
            "responseMimeType": "application/json",
        },
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            raw_data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini API HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise RuntimeError(f"Network or timeout error calling Gemini API: {exc}") from exc

    candidates = raw_data.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"Gemini returned no candidates: {raw_data.get('promptFeedback')}")

    first = candidates[0]
    parts = (first.get("content") or {}).get("parts") or []
    if not parts or "text" not in parts[0]:
        raise RuntimeError(
            f"Gemini response missing text (finishReason={first.get('finishReason')})."
        )
    return parts[0]["text"]


def validate_payload(raw_text: str) -> tuple[dict[str, str] | None, list[str]]:
    try:
        data = json.loads(strip_code_fences(raw_text))
    except json.JSONDecodeError as exc:
        return None, [f"Invalid JSON returned: {exc}"]

    if not isinstance(data, dict):
        return None, ["JSON root must be an object."]

    errors: list[str] = []
    payload: dict[str, str] = {}
    for key in REQUIRED_KEYS:
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"Missing or empty string field: '{key}'.")
        else:
            payload[key] = value.strip()

    if errors:
        return None, errors

    for field in ("title", "category", "summary", "readme"):
        if re.search(r"[^\x00-\x7F]", payload[field]):
            errors.append(f"Field '{field}' contains non-ASCII characters (emoji/symbols).")
        if BANNED_DAY_PATTERN.search(payload[field]):
            errors.append(f"Field '{field}' contains forbidden 'DAY-' or '365-day' label.")

    if len(payload["title"]) > 60:
        errors.append("Field 'title' must be 60 characters or fewer.")

    errors.extend(validate_code(payload["code"]))
    if errors:
        return None, errors

    with tempfile.TemporaryDirectory() as tmp_dir:
        temp_script = Path(tmp_dir) / "main.py"
        temp_script.write_text(payload["code"].rstrip() + "\n", encoding="utf-8")
        smoke_error = smoke_test_cli(temp_script)
        if smoke_error:
            return None, [smoke_error]

    return payload, []


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:40].rstrip("-") or "python-utility"


def update_root_readme(readme_path: Path, day_num: int, folder: str, payload: dict[str, str]) -> None:
    content = readme_path.read_text(encoding="utf-8")
    title = payload["title"].replace("|", "/").replace("\n", " ").strip()
    category = payload["category"].replace("|", "/").replace("\n", " ").strip()
    summary = payload["summary"].replace("|", "/").replace("\n", " ").strip()
    row = f"| {day_num:03d} | [{title}]({folder}/) | {category} | {summary} |"

    if TRACKER_MARKER not in content:
        updated = f"{content.rstrip()}\n{row}\n{TRACKER_MARKER}\n"
    else:
        updated = content.replace(TRACKER_MARKER, f"{row}\n{TRACKER_MARKER}", 1)

    readme_path.write_text(updated, encoding="utf-8")


def write_github_output(values: dict[str, str]) -> None:
    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        return
    with open(output_path, "a", encoding="utf-8") as fh:
        for key, value in values.items():
            safe_val = value.replace("\r", " ").replace("\n", " ")
            fh.write(f"{key}={safe_val}\n")


def main() -> int:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    model = os.environ.get("GEMINI_MODEL", "").strip()
    if not api_key or not model:
        print("Error: GEMINI_API_KEY and GEMINI_MODEL must be set.", file=sys.stderr)
        return 1

    if not ROOT_README_PATH.exists() or TRACKER_MARKER not in ROOT_README_PATH.read_text(encoding="utf-8"):
        print(f"Error: Add '{TRACKER_MARKER}' to root README.md before running.", file=sys.stderr)
        return 1

    roadmap = load_roadmap(ROADMAP_PATH)
    topic = find_next_topic(roadmap)
    if topic is None:
        print("No pending topics left in roadmap.json. Skipping run.")
        return 0

    day_num = get_next_day_number(REPO_ROOT)
    slug = slugify(topic["title"])
    folder = f"day-{day_num:03d}-{slug}"
    system_prompt = PROMPT_RULES_PATH.read_text(encoding="utf-8")

    base_prompt = (
        f"Build this standalone Python CLI utility:\n"
        f"- Title: {topic['title']}\n"
        f"- Category: {topic['category']}\n"
        f"- Specification: {topic['description']}\n\n"
        "Include a concise markdown README with Usage and Example commands (ASCII only)."
    )

    feedback: list[str] = []
    valid_payload: dict[str, str] | None = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        prompt = base_prompt
        if feedback:
            issues = "\n".join(f"- {err}" for err in feedback)
            prompt += f"\n\nYour previous attempt failed validation. Fix all of these issues:\n{issues}"

        print(f"[{folder}] Attempt {attempt}/{MAX_ATTEMPTS} for '{topic['title']}'...")
        try:
            raw_text = call_gemini(api_key, model, system_prompt, prompt)
        except RuntimeError as exc:
            print(f"API call failed: {exc}", file=sys.stderr)
            continue

        payload, errors = validate_payload(raw_text)
        if payload is not None:
            valid_payload = payload
            break

        feedback = errors
        print(f"Validation failed ({len(errors)} issue(s)): {errors}", file=sys.stderr)

    if valid_payload is None:
        print("Aborted: failed validation after all retry attempts. Nothing written.", file=sys.stderr)
        return 1

    target_dir = REPO_ROOT / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    (target_dir / "main.py").write_text(valid_payload["code"].rstrip() + "\n", encoding="utf-8")
    (target_dir / "README.md").write_text(valid_payload["readme"].rstrip() + "\n", encoding="utf-8")

    topic["status"] = "done"
    topic["folder"] = folder
    save_roadmap(ROADMAP_PATH, roadmap)
    update_root_readme(ROOT_README_PATH, day_num, folder, valid_payload)

    write_github_output({"folder": folder, "slug": slug})
    print(f"Success: created {folder}/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())