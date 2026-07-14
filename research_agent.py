import asyncio
import json
import os
from typing import List, Dict
from models import AppRecord, ExtractedData
from exa_extractor import ExaExtractor
from utils import save_to_json, save_to_csv
from config import logger


def load_existing_good(json_out: str) -> Dict[str, ExtractedData]:
    """Load previously-saved records that already have real (non-fallback) data.

    Lets a re-run resume: apps already researched successfully are kept and
    skipped, so we don't waste API calls redoing them.
    """
    good: Dict[str, ExtractedData] = {}
    if not os.path.exists(json_out):
        return good
    try:
        with open(json_out, encoding="utf-8") as f:
            for item in json.load(f):
                rec = ExtractedData(**item)
                if rec.authentication != ["Unknown"] or rec.access_model != "Unknown":
                    good[rec.id] = rec
    except Exception as e:
        logger.warning(f"Could not load existing results for resume: {e}")
    return good


class ResearchAgent:
    def __init__(self):
        self.extractor = ExaExtractor()
        self.results: List[ExtractedData] = []

    async def process_app(self, app: AppRecord) -> ExtractedData:
        logger.info(f"Processing app: {app.name}")
        try:
            return await self.extractor.extract(app)
        except Exception as e:
            logger.error(f"Unhandled error processing {app.name}: {e}")
            return self.extractor._fallback(app)

    async def run(self, apps: List[AppRecord], json_out: str, csv_out: str, resume: bool = True):
        existing = load_existing_good(json_out) if resume else {}
        if existing:
            logger.info(f"Resume: {len(existing)} apps already have data; they will be skipped.")

        for app in apps:
            if app.id in existing:
                self.results.append(existing[app.id])
                continue

            result = await self.process_app(app)
            self.results.append(result)

            # Save progress after each application.
            save_to_json(self.results, json_out)
            save_to_csv(self.results, csv_out)

            await asyncio.sleep(0.5)  # gentle pacing for the Exa connection

        # Final flush (covers the all-resumed case).
        save_to_json(self.results, json_out)
        save_to_csv(self.results, csv_out)
        done = sum(1 for r in self.results if r.access_model != "Unknown" or r.authentication != ["Unknown"])
        logger.info(f"Research completed. {done}/{len(self.results)} apps with real data.")
