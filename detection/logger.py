from datetime import datetime
import os
import threading
import pandas as pd


COLUMNS = ["Person ID", "Age", "Gender", "Senior Citizen", "Visit Time", "Source"]


class VisitorLogger:
    """Thread-safe CSV and Excel (.xlsx) logger for unique detected visitors."""

    def __init__(self, log_dir="logs"):
        self.log_dir = log_dir
        os.makedirs(self.log_dir, exist_ok=True)
        self.csv_path = os.path.join(self.log_dir, "visitors_log.csv")
        self.xlsx_path = os.path.join(self.log_dir, "visitors_log.xlsx")
        self._lock = threading.Lock()
        self._next_visitor_id = self._read_last_id() + 1

    def _read_last_id(self):
        if not os.path.exists(self.csv_path):
            return 0
        try:
            df = pd.read_csv(self.csv_path)
            if df.empty or "Person ID" not in df.columns:
                return 0
            return int(df["Person ID"].max())
        except Exception:
            return 0

    def log_visit(self, age, gender, is_senior, source):
        with self._lock:
            visitor_id = self._next_visitor_id
            self._next_visitor_id += 1
            visit_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            senior_flag = "Yes" if is_senior else "No"

            row = {
                "Person ID": visitor_id,
                "Age": int(age),
                "Gender": str(gender),
                "Senior Citizen": senior_flag,
                "Visit Time": visit_time,
                "Source": str(source),
            }
            new_df = pd.DataFrame([row], columns=COLUMNS)

            write_header = not os.path.exists(self.csv_path)
            new_df.to_csv(self.csv_path, mode="a", header=write_header, index=False)

            try:
                full_df = pd.read_csv(self.csv_path)
                full_df.to_excel(self.xlsx_path, index=False, engine="openpyxl")
            except Exception:
                # CSV always persists even if Excel file is currently open
                pass

            return row
