"""
Avi AI Agents Engine
Multi-agent coordination: Researcher, Writer, Planner, DevOps, Memory
"""

import os
import asyncio
from typing import List, Tuple, Dict
from dotenv import load_dotenv

load_dotenv()

class Agent:
    """Base agent class"""
    def __init__(self, name: str, role: str, skills: List[str], llm):
        self.name = name
        self.role = role
        self.skills = skills
        self.llm = llm

    async def run(self, task: str, context: str = "") -> str:
        prompt = f"""You are the {self.name} Agent specialized in: {self.role}
Your skills: {', '.join(self.skills)}

Task assigned to you: {task}
{f"Context available: {context[:1000]}" if context else ""}

Complete your part of the task with your specialization. Be specific and actionable."""

        result = await self.llm.chat(
            message=prompt,
            mode="agent",
            history=[],
            context=""
        )
        return result

class ResearcherAgent(Agent):
    def __init__(self, llm):
        super().__init__(
            name="Researcher",
            role="Information gathering, fact-finding, analysis, web research, data synthesis",
            skills=["web search", "fact checking", "data analysis", "summarization", "research"],
            llm=llm
        )

class WriterAgent(Agent):
    def __init__(self, llm):
        super().__init__(
            name="Writer",
            role="Content creation, drafting documents, emails, scripts, reports, creative writing",
            skills=["email drafting", "report writing", "content creation", "proofreading", "storytelling"],
            llm=llm
        )

class PlannerAgent(Agent):
    def __init__(self, llm):
        super().__init__(
            name="Planner",
            role="Goal decomposition, task planning, scheduling, project management, strategy",
            skills=["task decomposition", "timeline creation", "priority setting", "project planning", "OKRs"],
            llm=llm
        )

class DevOpsAgent(Agent):
    def __init__(self, llm):
        super().__init__(
            name="DevOps",
            role="Code writing, debugging, automation, API integration, system design",
            skills=["Python", "JavaScript", "API design", "automation scripts", "database queries", "DevOps"],
            llm=llm
        )

class MemoryAgent(Agent):
    def __init__(self, llm):
        super().__init__(
            name="Memory",
            role="Recalling past conversations, document knowledge, pattern recognition from history",
            skills=["context recall", "pattern recognition", "document retrieval", "knowledge synthesis"],
            llm=llm
        )

class AnalystAgent(Agent):
    def __init__(self, llm):
        super().__init__(
            name="Analyst",
            role="Data analysis, business intelligence, insights, recommendations, decision support",
            skills=["data analysis", "business insights", "trend analysis", "financial analysis", "reporting"],
            llm=llm
        )

# ─── Task Router ──────────────────────────────────────────────────────────────

TASK_KEYWORDS = {
    "Researcher": ["research", "find", "search", "what is", "who is", "how does", "facts", "information", "latest", "news"],
    "Writer": ["write", "draft", "create", "compose", "email", "letter", "report", "essay", "script", "article"],
    "Planner": ["plan", "schedule", "organize", "goal", "task", "timeline", "steps", "strategy", "project"],
    "DevOps": ["code", "program", "script", "debug", "function", "API", "automate", "build", "develop", "python", "javascript"],
    "Analyst": ["analyze", "analysis", "data", "chart", "insight", "compare", "trend", "metrics", "report", "statistics"],
    "Memory": ["remember", "recall", "previous", "history", "before", "earlier", "said", "mentioned"],
}

def select_agents(task: str) -> List[str]:
    """Intelligently select which agents are needed for a task"""
    task_lower = task.lower()
    selected = []

    for agent_name, keywords in TASK_KEYWORDS.items():
        if any(kw in task_lower for kw in keywords):
            selected.append(agent_name)

    # Always include at least Researcher + Writer for general tasks
    if not selected:
        selected = ["Researcher", "Writer"]
    elif len(selected) == 1 and selected[0] not in ["Writer", "DevOps"]:
        selected.append("Writer")

    return selected[:3]  # Max 3 agents per task for speed

# ─── Main Agent Coordinator ────────────────────────────────────────────────────

class AviAgents:
    def __init__(self, llm):
        self.llm = llm
        self.agents = {
            "Researcher": ResearcherAgent(llm),
            "Writer": WriterAgent(llm),
            "Planner": PlannerAgent(llm),
            "DevOps": DevOpsAgent(llm),
            "Memory": MemoryAgent(llm),
            "Analyst": AnalystAgent(llm),
        }
        print("✅ Agents ready: Researcher, Writer, Planner, DevOps, Memory, Analyst")

    async def run(self, task: str, context: str = "", history: List[dict] = None) -> Tuple[str, List[str]]:
        """
        Run multi-agent workflow for a complex task.
        Returns: (final_reply, agents_used)
        """
        # Select relevant agents
        agent_names = select_agents(task)
        agents_used = agent_names.copy()

        # Run selected agents in parallel
        agent_tasks = []
        for name in agent_names:
            agent = self.agents.get(name)
            if agent:
                agent_tasks.append((name, agent.run(task, context)))

        # Gather results
        agent_results = {}
        if agent_tasks:
            results = await asyncio.gather(*[t[1] for t in agent_tasks], return_exceptions=True)
            for i, (name, _) in enumerate(agent_tasks):
                if isinstance(results[i], Exception):
                    agent_results[name] = f"[Error: {str(results[i])}]"
                else:
                    agent_results[name] = results[i]

        # Synthesize all agent outputs into final response
        synthesis_prompt = f"""You are Avi AI OS — the master coordinator synthesizing outputs from multiple specialist agents.

ORIGINAL TASK: {task}

AGENT OUTPUTS:
{chr(10).join(f"[{name} Agent]: {output[:800]}" for name, output in agent_results.items())}

Now synthesize these into one powerful, comprehensive, coherent response for your owner.
Combine the best insights from all agents. Be intelligent, direct, and helpful.
Structure the response clearly. In Tenglish if appropriate."""

        final_reply = await self.llm.chat(
            message=synthesis_prompt,
            mode="normal",
            history=[],
            context=""
        )

        # Format with agent attribution
        formatted = f"**[Avi Agentic Mode — {len(agents_used)} agents deployed]**\n\n"
        for name, output in agent_results.items():
            formatted += f"**[{name} Agent]** → {output[:400]}...\n\n"
        formatted += f"---\n**[Final Synthesis]**\n{final_reply}"

        return formatted, agents_used

    async def run_single_agent(self, agent_name: str, task: str, context: str = "") -> str:
        """Run a specific agent directly"""
        agent = self.agents.get(agent_name)
        if not agent:
            return f"Agent '{agent_name}' not found"
        return await agent.run(task, context)

    def list_agents(self) -> List[Dict]:
        return [
            {"name": name, "role": agent.role, "skills": agent.skills}
            for name, agent in self.agents.items()
        ]
