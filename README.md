# 📚 Multi-Agent Children's Story Generator (AutoGen & AvalAI)

An advanced, collaborative multi-agent AI system built using **Microsoft AutoGen (`autogen_agentchat`)** and **AvalAI**. This project automates the creation of engaging, age-appropriate children's stories by decomposing the writing process into specialized cognitive roles: an **Author** who drafts the narrative, an **Editor** who rigorously reviews and critiques the content, and a **Storyteller** who finalizes the manuscript.

---

## 🌟 System Architecture & Workflow

The system utilizes a structured group chat topology where agents collaborate iteratively under strict safety and narrative constraints:

1. **Author Agent**: Drafts the initial story based on user-defined parameters (target age, moral lesson, theme, and specific constraints).
2. **Editor Agent**: Critically evaluates the draft for tone, engagement, vocabulary suitability, and safety compliance (e.g., ensuring zero frightening elements). Instead of generic praise, it provides direct, actionable feedback.
3. **Storyteller Agent**: Takes the approved draft from the collaboration loop and polishes it into a warm, publication-ready story format.
4. **Termination & Control**: Controlled via a strict maximum turn limit (`max_turns=6`) and termination keywords to prevent infinite loops and manage API costs.

---

## 🗂️ Project Directory Structure
```text
├── agent_pipeline.py    # Core multi-agent logic, agent definitions, and group chat setup
├── main.py              # CLI entry point, argument parsing, and JSON I/O handling
├── requirements.txt     # Python package dependencies
├── README.md            # Project documentation and execution instructions
├── report.md            # Detailed technical report and architecture analysis
├── .env.example         # Template for environment variables
├── .gitignore           # Git ignore file (protects .env and sensitive data)
├── prompts/             # System prompts defining individual agent behaviors
│   ├── author_prompt.txt
│   ├── editor_prompt.txt
│   └── storyteller_prompt.txt
├── examples/            # Sample input test cases and generated story outputs
│   ├── input_01.json
│   ├── output_01.json
│   ├── input_02.json
│   ├── output_02.json
│   ├── input_03.json
│   └── output_03.json
└── logs/                # Interaction logs capturing agent-to-agent dialogues
├── public_01_interaction.txt
├── public_02_interaction.txt
└── public_03_interaction.txt


⚙️ Prerequisites & Installation
	1. Requirements
	     - Python 3.10 or higher
	     - An active AvalAI API key

2. Clone & Install Dependencies
	Clone the repository to your local machine, navigate to the project directory, and install the required packages:

	bash
	git clone <repository-url>
	cd children-story-generator
	pip install -r requirements.txt

🔑 Configuration (.env Setup)
	To protect private credentials, your actual API key must never be committed to GitHub. Follow these steps to configure your environment:
	1. Create a .env file in the root directory by copying the example template:
	bash
	cp .env.example .env
   
	2. Open the .env file and insert your valid AvalAI API key and base URL:
	env
	AVALAI_API_KEY=your_actual_api_key_here
	AVALAI_BASE_URL=https://api.avalai.ir/v1
   
	(Alternatively, you can export the environment variables directly in your terminal/shell before execution).

📥 Input Configuration Format (input_01.json)
	The pipeline expects an input JSON file specifying the story parameters. Example format:

	json
	{
 	 "target_age": 6,
  	"theme": "Friendship and sharing",
	  "moral_lesson": "Sharing brings double joy",
	  "max_words": 300,
	  "forbidden_elements": ["scary monsters", "darkness"]
	}

🚀 Execution & Usage
	Run the multi-agent pipeline from the command line by specifying the input configuration file and the desired output path:

	bash
	python main.py --input examples/input_01.json --output examples/output_01.json
	CLI Arguments:
	--input: Path to the input JSON configuration file (Required).
	--output: Path where the final generated story JSON will be saved (Required).

📝 Logging & Debugging
	During execution, all agent-to-agent interactions, editorial critiques, and revision cycles are automatically recorded and saved inside the 	logs/ directory. You can inspect these log files to review the internal debate and decision-making process of the multi-agent team.