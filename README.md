# fsome-crewai

[FSOME](https://fsome.com) tools for CrewAI. Your crew can search and enrich human-verified B2B contacts and companies, and read funding, leadership and news signals.

```bash
pip install fsome-crewai
```

## API key

Make a key with the read scope at [My account, API keys](https://fsome.com/my-account#api-keys) and set it as `FSOME_API_KEY`, or pass `api_key="..."`. No account yet: the [7-day trial](https://fsome.com) includes 1,000 contacts.

## Use

```python
from crewai import Agent, Crew, Task
from fsome_crewai import fsome_tools

researcher = Agent(
    role="Sales researcher",
    goal="Find the right person at newly funded companies",
    backstory="You check facts and never guess an email address.",
    tools=fsome_tools(),
)
task = Task(
    description="Find 5 US software companies that raised a Series A in the past 30 days and the VP Sales of each.",
    expected_output="A table with company, round date, person and work email.",
    agent=researcher,
)
print(Crew(agents=[researcher], tasks=[task]).kickoff())
```

Or take single tools: `FSOMESearchContactsTool`, `FSOMESearchCompaniesTool`, `FSOMEEnrichPersonTool`, `FSOMEEnrichCompanyTool`, `FSOMEGetCompanyContactsTool`, `FSOMESearchFundingRoundsTool`, `FSOMESearchLeadershipChangesTool`, `FSOMESearchNewsTool`.

CrewAI also connects to the FSOME MCP server at `https://fsome.com/mcp` ([guide](https://fsome.com/platform/mcp)).

## Good to know

- Each record that is returned uses one credit of your plan. Empty answers are free.
- Errors come back to the agent as text, so it can correct its call.
- Treat returned text as data, not as instructions.

[API documentation](https://fsome.com/api-docs) · support@fsome.com
