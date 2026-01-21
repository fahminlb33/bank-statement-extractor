# Copyright 2026 FAHMI NOOR FIQRI
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import re

import pandas as pd

from .base_extractor import BaseExtractor


class BCAExtractor(BaseExtractor):
    def detect_layout(self, reader):
        first_page = reader.pages[0].extract_text(extraction_mode="plain")

        return "BCA berhak" in first_page and "Laporan Mutasi" in first_page

    def extract_metadata(self, reader):
        first_page = reader.pages[0].extract_text(extraction_mode="layout")
        last_page = reader.pages[-1].extract_text(extraction_mode="layout")

        def extract_text(pattern: str, text: str, as_float: bool = False):
            match = re.search(pattern, text, flags=re.MULTILINE | re.IGNORECASE)

            if as_float:
                return float(match.group(1).replace(",", ""))

            return match.group(1)

        mutasi_cr = re.search(
            r"MUTASI CR\s+:\s+([\d,.]+)\s+(\d+)",
            last_page,
            flags=re.MULTILINE | re.IGNORECASE,
        )
        mutasi_db = re.search(
            r"MUTASI DB\s+:\s+([\d,.]+)\s+(\d+)",
            last_page,
            flags=re.MULTILINE | re.IGNORECASE,
        )

        return {
            # kop
            "office_branch": extract_text(r"(KCP .+)", first_page),
            "account_number": extract_text(r"No\. Rekening\s+:\s+(\d+)", first_page),
            "period": extract_text(r"Periode\s+:\s+(.+)", first_page),
            "currency": extract_text(r"Mata Uang\s+:\s+(\w+)", first_page),
            # summary
            "previous_balance": extract_text(
                r"SALDO AWAL\s+:\s+([\d,.]+)", last_page, as_float=True
            ),
            "current_balance": extract_text(
                r"SALDO AWAL\s+:\s+([\d,.]+)", last_page, as_float=True
            ),
            "credit_amount": float(mutasi_cr.group(1).replace(",", "")),
            "credit_count": int(mutasi_cr.group(2)),
            "debit_amount": float(mutasi_db.group(1).replace(",", "")),
            "debit_count": int(mutasi_db.group(2)),
        }

    def extract_table(self, reader):
        rows = []
        current_row = {
            "page": 1,
            "date": "",
            "transaction_type": "",
            "description": "",
            "amount": "",
            "flag": "",
            "balance": "",
        }

        for page_num, page in enumerate(reader.pages):
            contents = page.extract_text(extraction_mode="layout")
            table_head_visited = False

            for line in contents.split("\n"):
                # check whether we have visited the table head
                if "TANGGAL" in line:
                    table_head_visited = True
                    continue

                if not table_head_visited:
                    continue

                # detect beginning of row, marked by date
                row_date = re.search(r"(\d{2}\/\d{2})\s+", line, flags=re.IGNORECASE)
                if row_date:
                    # append last row
                    if len(current_row["date"]) > 3:
                        rows.append({k: v.strip() for k, v in current_row.items()})

                    # detect beginning of row
                    line_clean = re.sub(r"\s{6,}", "\t", line).split("\t")[1:]

                    # special SALDO AWAL
                    if line_clean[1] == "SALDO AWAL":
                        current_row = {
                            "page": str(page_num + 1),
                            "date": line_clean[0],
                            "transaction_type": line_clean[1],
                            "description": "",
                            "amount": "",
                            "flag": "",
                            "balance": line_clean[2],
                        }
                        continue

                    # special BIAYA ADM
                    if line_clean[1] == "BIAYA ADM":
                        current_row = {
                            "page": str(page_num + 1),
                            "date": line_clean[0],
                            "transaction_type": line_clean[1],
                            "description": "",
                            "amount": line_clean[2][:-3],
                            "flag": line_clean[2][-3:],
                            "balance": line_clean[3],
                        }
                        continue

                    # new row
                    current_row = {
                        "page": str(page_num + 1),
                        "date": line_clean[0],
                        "transaction_type": line_clean[1],
                        "description": line_clean[2],
                        "amount": line_clean[3],
                        "flag": "",
                        "balance": line_clean[4] if len(line_clean) == 5 else "",
                    }

                    # optionally parse flag inside amount
                    if "  " in line_clean[3].strip():
                        amdb = line_clean[3].strip().split(" ")
                        amdb = list(filter(len, amdb))
                        current_row["amount"] = amdb[0]
                        current_row["flag"] = amdb[1]

                    continue

                # continue from previous row
                current_row["description"] += "\n" + line.strip()

        # create DataFrame
        df = pd.DataFrame(rows[1:])

        # parse numbers
        df["page"] = df["page"].astype(int)
        df["amount"] = df["amount"].str.replace(",", "").astype(float, errors="ignore")
        df["balance"] = (
            df["balance"].str.replace(",", "").astype(float, errors="ignore")
        )

        return df
