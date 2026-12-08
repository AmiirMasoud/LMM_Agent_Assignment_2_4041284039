# 📑 Technical Architecture & Project Report
**Project:** Multi-Agent Children's Story Generator  
**Framework:** Microsoft AutoGen (`autogen-agentchat`) & AvalAI  

---

## 1. System Architecture & Agent Roles

The core objective of this project is to automate high-quality, age-appropriate children's story generation by decomposing writing into specialized cognitive agents. Rather than relying on a single monolithic prompt, we utilize a collaborative agentic pipeline where each agent has bounded responsibilities and specialized persona constraints.

### The Agent Hierarchy

[User Input JSON]

│

▼

┌──────────────────┐

│ Author Agent │ ──► Drafts initial story based on theme, age & constraints

└────────┬─────────┘

│

▼

┌──────────────────┐

│ Editor Agent │ ──► Audits tone, vocabulary, age-appropriateness & safety limits

└────────┬─────────┘

│

▼

┌──────────────────┐

│ Storyteller Agent│ ──► Polishes cadence, removes stage directions, embeds moral & formats final output

└────────┬─────────┘

│

▼

[Final Publication-Ready JSON]


1. **Author Agent**:
   - **Role**: Creative content generator.
   - **Responsibility**: Interprets user constraints (`target_age`, `theme`, `moral_lesson`, `max_words`) and synthesizes an initial narrative draft with relatable characters and vivid plotlines.
2. **Editor Agent**:
   - **Role**: Quality gatekeeper and safety compliance auditor.
   - **Responsibility**: Scrutinizes drafts for sentence complexity, age appropriateness, pacing, and strict avoidance of `forbidden_elements`.
3. **Storyteller Agent**:
   - **Role**: Final stylist and publisher.
   - **Responsibility**: Takes the reviewed narrative and delivers the final publication-ready version optimized for read-aloud storytelling, ensuring smooth integration of the moral lesson.

---

## 2. End-to-End Workflow Diagram
```mermaid
sequenceDiagram
autonumber
actor CLI as main.py / CLI
participant Pipe as agent_pipeline.py
participant Auth as Author Agent
participant Edit as Editor Agent
participant Story as Storyteller Agent

CLI->>Pipe: Load input JSON parameters & normalize
Pipe->>Auth: Request initial story draft (Theme, Age, Constraints)
Auth->>Edit: Submit narrative draft
Edit->>Story: Forward audited and reviewed narrative
Story->>Pipe: Polish cadence, strip stage directions & format final text
Pipe->>CLI: Export final JSON output (story, moral, age_range, title)

3. Pipeline Coordination & Quality Control
To ensure deterministic execution, high performance, and prevent infinite loops or token exhaustion, the pipeline utilizes structured orchestration:

- Sequential Collaboration: Agents interact through a controlled multi-turn round-robin group chat (RoundRobinGroupChat), ensuring each specialist processes the narrative sequentially.
- Strict Guardrails: Prompts enforce safety constraints (banning fear, inappropriate themes, or complex language for young children) and mandate exact formatting rules.
- Post-Processing & Cleaning: Automated regex filters strip any unwanted emotional tags or stage directions (*(با خنده)*), guaranteeing clean output for downstream evaluators.

4. System Limitations
While the multi-agent approach significantly outperforms zero-shot LLM prompting, several inherent architectural limitations remain:

- Token Latency: Sequential execution across multiple specialized agents increases total inference time compared to single-prompt generations.
- Strict Word-Count Adherence: Language models occasionally drift outside exact target word counts, requiring downstream padding or truncation heuristics.
- Nuanced Semantic Safety: While explicit forbidden keywords are effectively caught, abstract or borderline thematic elements require careful system prompt calibration.

5. Failure Case Analysis & Diagnostics
To validate the robustness of our pipeline, we analyzed an edge-case test execution:

- Input Parameters:
Target Age: 5
Forbidden Elements: ["تاریکی و تنهایی ترسناک", "سرزنش و فریاد زدن"]
Theme: Exploring a dark cave.
- Failure Incident in Early Testing:
The Author agent initially introduced a minor character crying in fear inside a cave.
- Editor & Storyteller Intervention:
The Editor agent flagged the emotional distress (violating the forbidden elements regarding fear and scolding).
The pipeline successfully redirected the narrative tone toward an adventurous, joyful exploration with friends rather than fear and isolation.
- Lessons Learned:
Explicit definition of negative constraints in both Author and Editor prompts is vital for eliminating subtle emotional violations in children’s literature.