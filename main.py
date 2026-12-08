import argparse
import asyncio
import json
import os

from dotenv import load_dotenv
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.conditions import TextMentionTermination
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient

# Load environment variables securely from .env file
load_dotenv()


async def run_story_pipeline(input_data: dict) -> dict:
    """Main pipeline where the three AI agents collaborate to write,

    review, and finalize the children's story.
    """
    api_key = os.getenv("AVALAI_API_KEY")
    base_url = os.getenv("AVALAI_BASE_URL", "https://api.avalai.ir/v1")

    if not api_key:
        raise ValueError(
            "API key not found. Please set AVALAI_API_KEY in your .env file."
        )

    # Initialize the model client connecting to AvalAI
    model_client = OpenAIChatCompletionClient(
        model="gpt-4o-mini",
        api_key=api_key,
        base_url=base_url,
        model_info={
            "vision": False,
            "function_calling": True,
            "json_output": True,
            "family": "openai",
        },
    )

    # 1. Author Agent: writes the first draft based on child profile and requests
    author = AssistantAgent(
        name="Author",
        model_client=model_client,
        system_message=(
            "You are a creative children's book author. Write an engaging, "
            "imaginative, and age-appropriate short story based on the child's "
            "profile and story request. Include all required elements and "
            "avoid forbidden topics. Do not use the word TERMINATE."
        ),
    )

    # 2. Editor Agent: reviews the draft thoroughly and gives constructive feedback
    editor = AssistantAgent(
        name="Editor",
        model_client=model_client,
        system_message=(
            "You are a professional children's book editor. Review the story "
            "for age appropriateness, moral delivery, and constraints. "
            "Do not just say 'it is good'; give clear, actionable feedback if changes "
            "are needed. If everything is great, approve it. "
            "Do not use the word TERMINATE."
        ),
    )

    # 3. Storyteller Agent: polishes the final text and adds a nice conclusion
    storyteller = AssistantAgent(
        name="Storyteller",
        model_client=model_client,
        system_message=(
            "You are a warm and expressive storyteller. Take the final approved "
            "story, refine the prose, add narration cues and a wonderful concluding remark. "
            "Output the complete final story and write TERMINATE at the very end."
        ),
    )

    # Stop the chat when the Storyteller says TERMINATE
    termination = TextMentionTermination("TERMINATE")

    # Set up the team chat with a turn limit to control cost and time
    team = RoundRobinGroupChat(
        participants=[author, editor, storyteller],
        termination_condition=termination,
        max_turns=6,
    )

    # Prepare the prompt using input JSON data
    task_prompt = (
        "Please generate a children's story based on the following input:\n"
        f"- Child Profile: "
        f"{json.dumps(input_data.get('child', {}), ensure_ascii=False)}\n"
        f"- Story Request: "
        f"{json.dumps(input_data.get('story_request', {}), ensure_ascii=False)}"
    )

    # Run the agent team and stream their conversation
    stream = team.run_stream(task=task_prompt)
    last_message = ""
    log_messages = []

    async for message in stream:
        content = getattr(message, "content", None)
        source = getattr(message, "source", "Unknown")

        # Collect text messages for logging and extract the final story
        if isinstance(content, str) and content.strip():
            log_messages.append(f"[{source}]\n{content}\n" + "-" * 40 + "\n")
            if source == "Storyteller":
                last_message = content

    if not last_message:
        raise RuntimeError(
            "Failed to get the final story from the Storyteller."
        )

    # Remove the control keyword from the final output
    final_story = last_message.replace("TERMINATE", "").strip()

    # Automatically save the interaction log to the logs/ folder
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
    os.makedirs(log_dir, exist_ok=True)

    story_id = str(input_data.get("story_id", "default_01"))
    safe_story_id = "".join(
        char if char.isalnum() or char in ("-", "_") else "_"
        for char in story_id
    )
    log_path = os.path.join(log_dir, f"{safe_story_id}_interaction.log")

    with open(log_path, "w", encoding="utf-8") as log_file:
        log_file.write("\n".join(log_messages))

    print(f"Interaction log saved to {log_path}")

    # Build the final structured output dictionary required by the assignment
    child = input_data.get("child", {})
    story_request = input_data.get("story_request", {})
    child_age = child.get("age", 7)

    output_data = {
        "story_id": input_data.get("story_id", "default_01"),
        "title": f"داستان جادویی {child.get('first_name', 'کودک')}",
        "story": final_story,
        "moral": story_request.get("moral", "دوستی و مهربانی"),
        "age_range": f"{max(3, child_age - 1)}-{child_age + 2}",
    }

    await model_client.close()
    return output_data


def main():
    # Handle command-line arguments for input and output file paths
    parser = argparse.ArgumentParser(
        description="Multi-Agent Children's Story Generator"
    )
    parser.add_argument(
        "--input", required=True, help="Path to input JSON file"
    )
    parser.add_argument(
        "--output", required=True, help="Path to output JSON file"
    )
    args = parser.parse_args()

    # Ensure input directory exists
    input_dir = os.path.dirname(os.path.abspath(args.input))
    if input_dir:
        os.makedirs(input_dir, exist_ok=True)

    # Create a sample input file if it doesn't exist yet
    if not os.path.exists(args.input):
        sample_data = {
            "story_id": "public_01",
            "child": {
                "first_name": "آراد",
                "age": 7,
                "interests": ["فضا", "دایناسورها"],
                "character_favorite": "رایان مهربان",
                "reading_level": "ابتدایی",
            },
            "story_request": {
                "theme": "دوستی و همکاری",
                "moral": "کمک کردن به دیگران نشانه ضعف نیست",
                "setting": "یک ایستگاه فضایی",
                "target_word_count": 450,
                "include_must": ["یک دایناسور کوچک", "پایان امیدوارکننده"],
                "avoid": ["خشونت", "ترس شدید", "مرگ"],
            },
        }

        with open(args.input, "w", encoding="utf-8") as f:
            json.dump(sample_data, f, ensure_ascii=False, indent=4)
        print(f"Sample input created at: {args.input}")

    # Load input data
    with open(args.input, "r", encoding="utf-8") as f:
        input_data = json.load(f)

    # Run the asynchronous story pipeline
    result = asyncio.run(run_story_pipeline(input_data))

    # Ensure output directory exists and save the result JSON
    output_dir = os.path.dirname(os.path.abspath(args.output))
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=4)

    print(f"Story successfully generated and saved to {args.output}")


if __name__ == "__main__":
    main()
