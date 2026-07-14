import asyncio
import os
from utils import load_apps_csv
from research_agent import ResearchAgent
from config import logger

async def main():
    logger.info("Starting Composio Research Agent")
    
    input_file = "apps.csv"
    json_out = os.path.join("output", "research.json")
    csv_out = os.path.join("output", "research.csv")
    
    apps = load_apps_csv(input_file)
    if not apps:
        logger.error(f"No apps found in {input_file} or file does not exist.")
        return
    
    logger.info(f"Loaded {len(apps)} applications to research.")
    
    agent = ResearchAgent()
    await agent.run(apps, json_out, csv_out)
    
if __name__ == "__main__":
    asyncio.run(main())
