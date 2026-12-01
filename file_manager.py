import os
import re
import pandas as pd
import sys
import logging

# -------------------------
# Path handling
# -------------------------
def get_base_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


# -------------------------
# Extract metadata
# -------------------------
def extract_metadata(filepath, return_dict=False):

    try:
        df = pd.read_excel(filepath, header=None, nrows=10)
        header_text = "\n".join(df[0].astype(str))

        country = re.search(r"Country:\s*(.+)", header_text)
        year = re.search(r"Year:\s*(\d{4})", header_text)
        age = re.search(r"Age group:\s*'?(.*?)'?\n", header_text)
        sex = re.search(r"Sex:\s*(.+)", header_text)

        if not all([country, year, age, sex]):
            return None

        metadata = {
            "country": country.group(1).strip(),
            "year": year.group(1).strip(),
            "age": age.group(1).strip(),
            "sex": sex.group(1).strip()
        }

        if return_dict:
            return metadata

        # Clean names
        country_clean = metadata["country"].replace(" ", "_")
        age_clean = metadata["age"].replace(" ", "_").replace("<_1_year", "0")

        new_name = f"{country_clean}-{metadata['year']}-{age_clean}-{metadata['sex']}.xlsx"
        return new_name

    except Exception as e:
        logging.error(f"Metadata extraction failed: {e}")
        return None


# -------------------------
# Rename files
# -------------------------
def rename_file():

    folder = os.path.join(get_base_path(), "sheets")

    if not os.path.exists(folder):
        return

    for file in os.listdir(folder):

        if not file.endswith(".xlsx"):
            continue

        if "-" in file:
            continue

        file_path = os.path.join(folder, file)
        new_name = extract_metadata(file_path)

        if new_name:
            new_path = os.path.join(folder, new_name)

            if not os.path.exists(new_path):
                os.rename(file_path, new_path)
            else:
                print(f"Skipped duplicate: {new_name}")


# -------------------------
# Scan files
# -------------------------
def scan_available_files():

    folder = os.path.join(get_base_path(), "sheets")

    saf_results = {
        "saf_locations": set(),
        "saf_years": set(),
        "saf_ages": set(),
        "saf_sexes": set(),
        "saf_files": []
    }

    if not os.path.exists(folder):
        return saf_results

    try:
        for file in os.listdir(folder):

            if not file.endswith(".xlsx"):
                continue

            file_path = os.path.join(folder, file)
            metadata = extract_metadata(file_path, return_dict=True)

            if not metadata:
                continue

            metadata["saf_filename"] = file
            saf_results["saf_files"].append(metadata)

            saf_results["saf_locations"].add(metadata["country"])
            saf_results["saf_years"].add(metadata["year"])
            saf_results["saf_ages"].add(metadata["age"])
            saf_results["saf_sexes"].add(metadata["sex"])

        return saf_results

    except Exception as e:
        logging.error(f"Scan failed: {e}")
        return saf_results