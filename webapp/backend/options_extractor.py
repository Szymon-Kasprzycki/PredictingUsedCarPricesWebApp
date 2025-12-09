from pathlib import Path
from typing import Dict, List, Any
import json
import traceback
from collections import defaultdict

import pandas as pd

from data_config import COLUMNS_GROUPS

DIRECTORY = Path("./data")
FILENAME_PATTERN = "listings_2025-*.csv"


def build_hierarchical_columns_map(df: pd.DataFrame) -> Dict[str, Any]:
    make_model_map = defaultdict(set)

    assert len(COLUMNS_GROUPS["hierarchical"]) == 2

    df_clean = df.dropna(subset=COLUMNS_GROUPS["hierarchical"]).copy()
    for col in COLUMNS_GROUPS["hierarchical"]:
        df_clean[col] = df_clean[col].astype(str).str.strip()

    # Group by make -> model
    for make in df_clean["make"].dropna().unique():
        make_str = make.lower()
        make_df = df_clean[df_clean["make"].str.lower() == make_str]

        for model in make_df["model"].dropna().unique():
            model_str = model.lower()
            make_model_map[make_str].add(model_str)

    make_model_option_list = []
    for make_key, model_list in sorted(make_model_map.items()):
        make_entry = {
            "value": make_key,
            "label": make_key,
            "models": [
                {"value": model_key, "label": model_key}
                for model_key in sorted(model_list)
            ],
        }
        make_model_option_list.append(make_entry)

    return make_model_option_list


def extract_simple_lists(df: pd.DataFrame) -> Dict[str, List[str]]:
    options = {}

    for field in COLUMNS_GROUPS["simple_list"]:
        if field in df.columns:
            unique_vals = df[field].replace("", pd.NA).dropna().unique()
            options[field] = sorted(
                [
                    str(val).strip()
                    for val in unique_vals
                    if str(val).strip() and str(val).strip().lower() != "nan"
                ]
            )
        else:
            options[field] = []

    return options


def extract_options(use_existing=True) -> Dict[str, Any]:
    if use_existing:
        try:
            with open(DIRECTORY / "options.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            pass

    files = sorted(DIRECTORY.glob(FILENAME_PATTERN))
    if not files:
        raise FileNotFoundError(f"No matching CSV files found in {DIRECTORY}")

    all_dfs = []
    for file in files:
        try:
            df = pd.read_csv(file, low_memory=False)
            all_dfs.append(df)
            print(f"Loaded {file.name} - {len(df)} rows")
        except Exception as e:
            print(f"Error reading {file.name}: {e}")
            continue

    if not all_dfs:
        raise ValueError("No valid CSV files could be loaded")

    combined_df = pd.concat(all_dfs, ignore_index=True)
    hierarchy_map = build_hierarchical_columns_map(combined_df)
    simple_lists = extract_simple_lists(combined_df)

    return {"hierarchy_map": hierarchy_map, "simple_lists": simple_lists}


def main():
    try:
        options = extract_options(use_existing=False)

        output_file = DIRECTORY / "options.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(options, f, ensure_ascii=False, indent=2)
        print(f"Options saved to {output_file}")

    except Exception:
        traceback.print_exc()


if __name__ == "__main__":
    main()
