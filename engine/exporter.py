from __future__ import annotations

import json
import os
from typing import Dict, List, Optional, Tuple

import pandas as pd
import pymupdf

from engine.tracking import TRACKING_COLUMNS, backfill

PNG_DPI = 200

# Where a card landed in a rendered PDF. These are layout facts, not posting
# facts: the renderer writes them onto the cards it drew, so exporting them
# left the JSON describing only its first page and the CSV describing none.
LAYOUT_FIELDS = ("page", "page_theme")

EXPORT_COLUMNS = [
    'rank',
    'match_value',
    'match_kind',
    'resume_track',
    'match_score',
    'badge',
    'unverified',
    'title',
    'company',
    'location',
    'platform',
    'domain',
    'min_amount',
    'max_amount',
    'currency',
    'salary_period',
    'comp',
    'converted_currency',
    'converted_min_amount',
    'converted_max_amount',
    'converted_period',
    'fx_rate',
    'fx_as_of',
    'converted_comp',
    'benefits',
    'has_extended_response',
    'app_format',
    'url',
    'key_matches',
    'missing_skills',
    'playbook',
    'summary',
    'requirements',
    'alignment',
    'concerns',
    'portfolio_url',
    'portfolio_pieces',
    'portfolio_fit',
    'portfolio_highlight',
    'description'
]

def export_to_csv(
    jobs: List[Dict],
    output_path: str,
    *,
    tracking: bool = False,
    previous: Optional[Dict[str, Dict[str, str]]] = None,
) -> Tuple[int, int]:
    """Write the sweep results to CSV.

    ``tracking`` appends the job-tracking columns after ``description``, and
    ``previous`` fills them with values from earlier exports of the same profile.
    A sweep that found nothing still writes the header row, so every requested
    format exists whatever the result: a missing CSV read as a broken export.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    rows = []
    for j in jobs:
        row = dict(j)
        if isinstance(row.get('key_matches'), list):
            row['key_matches'] = ", ".join(row['key_matches'])
        if isinstance(row.get('missing_skills'), list):
            row['missing_skills'] = ", ".join(row['missing_skills'])
        if isinstance(row.get('portfolio_pieces'), list):
            row['portfolio_pieces'] = ", ".join(row['portfolio_pieces'])
        rows.append(row)

    columns = list(EXPORT_COLUMNS)
    if tracking:
        for row in rows:
            for col in TRACKING_COLUMNS:
                row.setdefault(col, "")
        backfill(rows, previous)
        columns += TRACKING_COLUMNS

    df = pd.DataFrame(rows)
    for col in columns:
        if col not in df.columns:
            df[col] = ""

    df = df[columns]
    df.to_csv(output_path, index=False, encoding='utf-8')
    return len(df), len(df.columns)

def export_to_json(jobs: List[Dict], output_path: str):
    """Write the roles as a JSON array.

    Every row carries the same keys: the layout fields are dropped, and an empty
    sweep writes ``[]``. The CSV draws its columns from ``EXPORT_COLUMNS``, so the
    two files describe the same row shape in the same order.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    rows = [
        {key: value for key, value in dict(job).items() if key not in LAYOUT_FIELDS}
        for job in jobs
    ]
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)

def export_to_png(pdf_path: str, output_stem: str, dpi: int = PNG_DPI) -> List[str]:
    """Rasterize each page of a report PDF into a PNG image.

    A single-page PDF writes ``{output_stem}.png``; multi-page PDFs write
    ``{output_stem}_page{N}.png`` for each page. Returns the written paths.
    """
    os.makedirs(os.path.dirname(output_stem) or ".", exist_ok=True)
    paths: List[str] = []
    with pymupdf.open(pdf_path) as doc:
        total = doc.page_count
        for index, page in enumerate(doc):
            suffix = "" if total == 1 else f"_page{index + 1}"
            png_path = f"{output_stem}{suffix}.png"
            page.get_pixmap(dpi=dpi).save(png_path)
            paths.append(os.path.realpath(png_path))
    return paths
