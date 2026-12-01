import pandas as pd
import tkinter as tk
from tkinter import messagebox
import os
import sys
import logging
import importlib.util
import file_manager as fm

# -------------------------
# Logging
# -------------------------
logging.basicConfig(
    filename="app.log",
    level=logging.ERROR,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# -------------------------
# Path handling
# -------------------------
def get_base_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


# -------------------------
# Load ICD codes externally
# -------------------------
def load_icd_codes():
    try:
        path = os.path.join(get_base_path(), "icd_codes.py")
        spec = importlib.util.spec_from_file_location("icd_codes", path)
        icd = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(icd)
        return icd
    except Exception as e:
        logging.error(f"Failed to load icd_codes.py: {e}")
        return None


icd = load_icd_codes()

# -------------------------
# Read single file
# -------------------------
def db_read(search_code, excel_file):
    try:
        metadata = fm.extract_metadata(excel_file, return_dict=True)
        if not metadata:
            return None

        df = pd.read_excel(excel_file, skiprows=1)
        df.columns = [col.strip() for col in df.columns]

        if "ICD code" not in df.columns or "Number of deaths" not in df.columns:
            return None

        df = df.dropna(subset=["ICD code", "Number of deaths"])
        df["Number of deaths"] = pd.to_numeric(df["Number of deaths"], errors="coerce").fillna(0)

        selected = df[df["ICD code"].isin(search_code)]
        selected_deaths = int(selected["Number of deaths"].sum())

        metabolic = df[df["ICD code"].isin(icd.Inherited_metabolic_disorders)]
        metabolic_deaths = int(metabolic["Number of deaths"].sum())

        total = df[df["ICD code"].isin(icd.Total)]
        total_deaths = int(total["Number of deaths"].sum())

        return {
            "metadata": metadata,
            "selected": selected_deaths,
            "metabolic": metabolic_deaths,
            "total": total_deaths
        }

    except Exception as e:
        logging.error(f"Error reading {excel_file}: {e}")
        return None


# -------------------------
# GUI
# -------------------------
def main():

    if not icd:
        print("ICD codes failed to load.")
        return

    file_cache = {}

    window = tk.Tk()
    window.title("WHO Database Parser")
    window.geometry("950x650")
    window.configure(bg="#e8f5e9")

    tk.Label(window, text="WHO Database Parser",
             bg="#e8f5e9", font=("Arial", 20, "bold")).pack(pady=10)

    fm.rename_file()
    scan = fm.scan_available_files()

    available_files = scan["saf_files"]

    # Dropdown filters
    years = sorted(scan["saf_years"])
    ages = sorted(scan["saf_ages"])
    sexes = sorted(scan["saf_sexes"])

    selected_year = tk.StringVar(value="Select Year")
    selected_age = tk.StringVar(value="Select Age")
    selected_sex = tk.StringVar(value="Select Sex")

    frame = tk.Frame(window, bg="#e8f5e9")
    frame.pack()

    def dropdown(label, var, options, col):
        tk.Label(frame, text=label, bg="#e8f5e9").grid(row=0, column=col)
        tk.OptionMenu(frame, var, *options).grid(row=1, column=col)

    dropdown("Year", selected_year, years, 1)
    dropdown("Age", selected_age, ages, 2)
    dropdown("Sex", selected_sex, sexes, 3)

    # ICD selection
    icd_groups = {k: v for k, v in vars(icd).items() if isinstance(v, list)}
    icd_list = list(icd_groups.keys())
    selected_icd = tk.StringVar(value=icd_list[0])

    tk.Label(window, text="Select ICD Code", bg="#e8f5e9").pack()
    tk.OptionMenu(window, selected_icd, *icd_list).pack()

    # -------------------------
    # Multi-select listbox
    # -------------------------
    tk.Label(window, text="Select Countries to Compare", bg="#e8f5e9").pack()

    listbox = tk.Listbox(window, selectmode=tk.MULTIPLE, width=50)
    listbox.pack()

    def populate_listbox():
        listbox.delete(0, tk.END)
        for file in available_files:
            if (
                file["year"] == selected_year.get()
                and file["age"] == selected_age.get()
                and file["sex"] == selected_sex.get()
            ):
                listbox.insert(tk.END, f"{file['country']} ({file['saf_filename']})")

    tk.Button(window, text="Load Matching Files", command=populate_listbox).pack(pady=5)

    result_label = tk.Label(window, text="", bg="#e8f5e9", justify="left")
    result_label.pack(pady=10)

    # -------------------------
    # Comparison + Export
    # -------------------------
    def run_comparison():

        folder = os.path.join(get_base_path(), "sheets")

        selected_indices = listbox.curselection()
        if len(selected_indices) < 2:
            messagebox.showerror("Error", "Select at least 2 files.")
            return

        results = []

        for idx in selected_indices:
            text = listbox.get(idx)
            filename = text.split("(")[-1].strip(")")

            path = os.path.join(folder, filename)

            if path in file_cache:
                data = file_cache[path]
            else:
                data = db_read(icd_groups[selected_icd.get()], path)
                file_cache[path] = data

            if not data:
                continue

            meta = data["metadata"]

            results.append({
                "Country": meta["country"],
                "Selected Deaths": data["selected"],
                "Metabolic Deaths": data["metabolic"],
                "Total Deaths": data["total"],
                "% Selected": round((data["selected"]/data["total"])*100, 2) if data["total"] else 0,
                "% Metabolic": round((data["metabolic"]/data["total"])*100, 2) if data["total"] else 0
            })

        df = pd.DataFrame(results)

        if df.empty:
            result_label.config(text="No valid data.", fg="red")
            return

        # Display preview
        result_label.config(text=df.to_string(index=False), fg="black")

        # Save CSV
        output_path = os.path.join(get_base_path(), "comparison_output.csv")
        df.to_csv(output_path, index=False)

        messagebox.showinfo("Success", f"Saved to {output_path}")

    tk.Button(window, text="Run Comparison & Export",
              command=run_comparison,
              bg="#4CAF50", fg="white").pack(pady=10)

    window.mainloop()


main()

# Designed and Created by James Stanway
# https://www.linkedin.com/in/james-stanway-a1a33229b/
# https://github.com/JimStanway
