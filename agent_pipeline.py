import argparse
import asyncio
import json
import os
import re
from pathlib import Path
from typing import Any, Tuple

from dotenv import load_dotenv
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient


# ============================================================
# 1. Configuration
# ============================================================

load_dotenv()

api_key = os.getenv("AVALAI_API_KEY")
base_url = os.getenv(
    "AVALAI_BASE_URL",
    "https://api.avalai.ir/v1"
)

MODEL_NAME = "gpt-4o"

if not api_key:
    raise ValueError(
        "متغیر AVALAI_API_KEY در فایل .env پیدا نشد."
    )


# ============================================================
# 2. Create AvalAI
# ============================================================

model_client = OpenAIChatCompletionClient(
    model=MODEL_NAME,
    api_key=api_key,
    base_url=base_url,
    model_info={
        "vision": False,
        "function_calling": True,
        "json_output": False,
        "structured_output": False,
        "family": "gpt-4o",
    },
)


# ============================================================
# 3. Defining Agents
# ============================================================

author_agent = AssistantAgent(
    name="Author",
    model_client=model_client,
    system_message=(
        "You are a creative children's book author. "
        "Write an original, imaginative, safe, and age-appropriate "
        "children's story based strictly on the provided requirements. "
        "Respect the child's age, interests, theme, moral lesson, "
        "maximum word count, and forbidden elements. "
        "Ensure the moral lesson is naturally woven into the events "
        "and forms the core message of the ending. "
        "Do not explain your process. "
        "Return a complete story draft for the Editor."
    ),
)


editor_agent = AssistantAgent(
    name="Editor",
    model_client=model_client,
    system_message=(
        "You are a professional children's literature editor. "
        "Review the Author's story and rewrite the complete story. "
        "Do not only provide comments. "
        "Correct grammar, structure, pacing, clarity, age suitability, "
        "safety, moral consistency, word count, and forbidden elements. "
        "Ensure the final paragraph clearly and naturally conveys "
        "the requested moral lesson. "
        "Preserve creativity and the child's interests. "
        "Return only the complete revised story for the Storyteller."
    ),
)


storyteller_agent = AssistantAgent(
    name="Storyteller",
    model_client=model_client,
    system_message=(
        "You are the final children's storyteller. "
        "Use the Editor's revised story and produce a polished final story. "
        "The final response MUST follow this exact format:\n\n"
        "TITLE: A creative story title\n"
        "STORY:\n"
        "The complete story text...\n\n"
        "CRITICAL RULES:\n"
        "1. Return only TITLE and STORY.\n"
        "2. Do not mention agents, prompts, editing, or technical details.\n"
        "3. Keep the story safe, coherent, age-appropriate, and within the requested word limit.\n"
        "4. ABSOLUTELY NO stage directions, action descriptions, emotions, or notes in parentheses or asterisks "
        "(e.g., *(با خنده)*, *(نگران)*, [صدا]). The output must be pure, continuous narrative text only.\n"
        "5. The very final paragraph of the STORY section MUST naturally and clearly "
        "express the requested moral lesson as a seamless part of the narrative's conclusion. "
        "Do NOT use any labels, headings, prefixes, or tags like 'Moral:', 'نتیجه:', 'مفهوم اخلاقی:', "
        "or anything similar. It must read just like the last narrative paragraph of the book."
    ),
)


# ============================================================
# 4. functions
# ============================================================

def first_not_none(*values: Any, default: Any = None) -> Any:
    for value in values:
        if value is not None and value != "":
            return value
    return default


def format_value(value: Any) -> str:
    if value is None:
        return "Not specified"
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False, indent=2)
    return str(value)


def normalize_input(input_data: dict) -> dict:
    child = input_data.get("child", {})
    story_request = input_data.get("story_request", {})

    if not isinstance(child, dict):
        child = {}
    if not isinstance(story_request, dict):
        story_request = {}

    story_id = first_not_none(
        input_data.get("story_id"),
        input_data.get("id"),
        default="story_01"
    )

    # Addition of `first_name` for compatibility with the E2 structure
    child_name = first_not_none(
        input_data.get("name"),
        child.get("first_name"),
        child.get("name"),
        default="Child"
    )

    age = first_not_none(
        input_data.get("age"),
        child.get("age"),
        input_data.get("target_age"),
        story_request.get("target_age"),
        default="Not specified"
    )

    interests = first_not_none(
        input_data.get("interests"),
        child.get("interests"),
        default=[]
    )

    theme = first_not_none(
        input_data.get("theme"),
        input_data.get("subject"),
        story_request.get("theme"),
        story_request.get("subject"),
        default="An imaginative adventure"
    )

    # Addition of target_word_count for compatibility with the E2 structure
    max_words = first_not_none(
        input_data.get("max_words"),
        input_data.get("length"),
        story_request.get("max_words"),
        story_request.get("length"),
        story_request.get("target_word_count"),
        default="Not specified"
    )

    # Addition of 'moral' for compatibility with the E2 structure
    moral_lesson = first_not_none(
        input_data.get("moral_lesson"),
        story_request.get("moral_lesson"),
        story_request.get("moral"),
        default="A positive and age-appropriate lesson"
    )

    # Addition of 'avoid' for compatibility with the E2 structure.
    forbidden_elements = first_not_none(
        input_data.get("forbidden_elements"),
        input_data.get("prohibition"),
        story_request.get("forbidden_elements"),
        story_request.get("prohibition"),
        story_request.get("avoid"),
        default=[]
    )

    return {
        "story_id": str(story_id),
        "child_name": child_name,
        "age": age,
        "interests": interests,
        "theme": theme,
        "max_words": max_words,
        "moral_lesson": moral_lesson,
        "forbidden_elements": forbidden_elements,
    }



def build_story_prompt(input_data: dict) -> str:
    data = normalize_input(input_data)
    return f"""
Create a high-quality children's story using these requirements.

Child's name:
{format_value(data["child_name"])}

Target age:
{format_value(data["age"])}

Child's interests:
{format_value(data["interests"])}

Main theme:
{format_value(data["theme"])}

Maximum word count:
{format_value(data["max_words"])}

Moral lesson:
{format_value(data["moral_lesson"])}

Forbidden elements:
{format_value(data["forbidden_elements"])}

Strict requirements:
1. Write an original and creative story.
2. Make the story suitable for the target age.
3. Do not include forbidden elements.
4. Respect the maximum word count.
5. Use the child's interests naturally.
6. Integrate the positive moral lesson smoothly into the narrative.
7. End the story naturally with a paragraph or sentence that clearly communicates the requested moral lesson. Do not add a separate "Moral:" section.
8. The final Storyteller response must use exactly this format:

TITLE: ...
STORY:
...
""".strip()


def extract_message_content(message: Any) -> str:
    content = getattr(message, "content", message)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                parts.append(str(item.get("text", item.get("content", item))))
            else:
                parts.append(str(getattr(item, "text", item)))
        return "\n".join(parts)
    return str(content)


def clean_model_text(text: str) -> str:
    if not text:
        return ""
    return str(text).strip()


def extract_title_and_story(raw_text: str, fallback_title: str) -> Tuple[str, str]:
    text = clean_model_text(raw_text)
    if not text:
        return fallback_title, ""

    title = ""
    story = text

    title_match = re.search(r"(?im)^\s*(?:TITLE|عنوان)\s*:\s*(.+?)\s*$", text)
    story_match = re.search(r"(?im)^\s*(?:STORY|داستان)\s*:\s*", text)

    if title_match:
        title = title_match.group(1).strip()

    if story_match:
        story = text[story_match.end():].strip()
    elif title_match:
        story = (text[:title_match.start()] + text[title_match.end():]).strip()

    if not title:
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        if len(lines) >= 2 and len(lines[0]) <= 120 and not lines[0].endswith((".", "؟", "!")):
            title = lines[0]
            story = "\n".join(lines[1:]).strip()

    if not title:
        title = fallback_title

    title = re.sub(r"^(?:TITLE|عنوان)\s*:\s*", "", title, flags=re.IGNORECASE).strip()
    story = re.sub(r"^(?:STORY|داستان)\s*:\s*", "", story, flags=re.IGNORECASE).strip()

    return clean_model_text(title), clean_model_text(story)


# ============================================================
# 5. Run Pipline and export
# ============================================================

async def run_story_pipeline(input_data: dict) -> dict:
    normalized = normalize_input(input_data)
    story_id = normalized["story_id"]
    prompt = build_story_prompt(input_data)

    team = RoundRobinGroupChat(
        participants=[author_agent, editor_agent, storyteller_agent],
        max_turns=3,
    )

    result = await team.run(task=prompt)
    messages = getattr(result, "messages", [])

    logs_directory = Path("logs")
    logs_directory.mkdir(parents=True, exist_ok=True)
    log_path = logs_directory / f"{story_id}_interaction.log"

    with log_path.open("w", encoding="utf-8") as log_file:
        log_file.write(f"=== Interaction Log: {story_id} ===\n\n")
        if messages:
            for message in messages:
                source = getattr(message, "source", "UnknownAgent")
                content = extract_message_content(message)
                log_file.write(f"[{source}]\n{content}\n" + "-" * 80 + "\n")
        else:
            log_file.write(extract_message_content(result))

    raw_final_text = extract_message_content(messages[-1]) if messages else extract_message_content(result)
    fallback_title = f"ماجرای {normalized['theme']}" if normalized['theme'] else "یک ماجرای شگفت‌انگیز"

        # 1-  Extracting the title and final text of the story from the output of the storyteller agent
    title, story = extract_title_and_story(raw_final_text, fallback_title)

    # 2- Automatic removal of any stage directions or potential expressions enclosed in parentheses or asterisks.
    import re
    story = re.sub(r'\*[^*]+\*', '', story)
    story = re.sub(r'\([^)]+\)', '', story)
    story = re.sub(r'\[[^\]]+\]', '', story)
    story = re.sub(r'\s{2,}', ' ', story).strip()

    # 3- 100% guarantee of the presence of the moral concept in the final paragraph (without repetition)
    moral_lesson = normalized.get("moral_lesson", "")
    if moral_lesson and moral_lesson not in story:
        story = story.strip() + f"\n\nدر نهایت، این ماجرا به ما یاد داد که {moral_lesson}."

    # 4- Final check to ensure the story text is not empty
    if not story:
        raise RuntimeError("متن نهایی داستان خالی است.")

    # 5- Full alignment of the output keys with the standard structure of Exercise E2
    return {
        "story_id": story_id,
        "title": title,
        "story": story,
        "moral": moral_lesson,
        "age_range": normalized.get("age", "6-9"),
    }


async def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-Agent Children's Story Generator")
    parser.add_argument("--input", required=True, help="مسیر فایل JSON ورودی")
    parser.add_argument("--output", required=True, help="مسیر فایل JSON خروجی")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"فایل ورودی پیدا نشد: {input_path.resolve()}")

    with input_path.open("r", encoding="utf-8") as f:
        input_data = json.load(f)

    print("Starting multi-agent story pipeline...")
    final_output = await run_story_pipeline(input_data)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(final_output, f, ensure_ascii=False, indent=2)

    print("Pipeline completed successfully.")
    print(f"Output saved to: {output_path.resolve()}")


if __name__ == "__main__":
    asyncio.run(main())
