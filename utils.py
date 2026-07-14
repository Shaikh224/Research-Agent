import csv
import json
import os
from typing import List
from models import AppRecord, ExtractedData

def load_apps_csv(filepath: str) -> List[AppRecord]:
    apps = []
    if not os.path.exists(filepath):
        return apps
    with open(filepath, mode='r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if None in row:
                extra = ",".join(row.pop(None))
                row["description"] = f"{row.get('description', '')},{extra}"
            apps.append(AppRecord(**row))
    return apps

def save_to_json(data: List[ExtractedData], filepath: str):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump([item.model_dump() for item in data], f, indent=2)

def save_to_csv(data: List[ExtractedData], filepath: str):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    if not data:
        return
    
    # Flatten the api_surface for CSV
    headers = [
        "id", "name", "category", "description", "authentication",
        "access_model", "rest", "graphql", "sdk", "webhooks",
        "api_size", "mcp", "buildable", "primary_blocker", "evidence_urls"
    ]

    with open(filepath, mode='w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for item in data:
            row = {
                "id": item.id,
                "name": item.name,
                "category": item.category,
                "description": item.description,
                "authentication": json.dumps(item.authentication),
                "access_model": item.access_model,
                "rest": item.api_surface.rest,
                "graphql": item.api_surface.graphql,
                "sdk": item.api_surface.sdk,
                "webhooks": item.api_surface.webhooks,
                "api_size": item.api_surface.size,
                "mcp": item.mcp,
                "buildable": item.buildable,
                "primary_blocker": item.primary_blocker,
                "evidence_urls": json.dumps(item.evidence_urls)
            }
            writer.writerow(row)
