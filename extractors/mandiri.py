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


class BankMandiriExtractor(BaseExtractor):
    def detect_layout(self, reader):
        first_page = reader.pages[0].extract_text(extraction_mode="plain")

        return "mandiri call 14000" in first_page

    def extract_metadata(self, reader):
        last_page = reader.pages[-1].extract_text(extraction_mode="layout")

        def extract_balance(pattern: str):
            value = re.search(
                pattern, last_page, flags=re.MULTILINE | re.IGNORECASE
            ).group(1)
            value = value.replace(",", "")
            return float(value)

        return {
            "previous_balance": extract_balance(r"SALDO AWAL.+:\s+([\d,.]+)"),
            "current_balance": extract_balance(r"Saldo Akhir.+:\s+([\d,.]+)"),
            "credit_amount": extract_balance(r"Mutasi Kredit.+:\s+([\d,.]+)"),
            "debit_amount": extract_balance(r"Mutasi Debit.+:\s+([\d,.]+)"),
        }

    def extract_table(self, reader):
        rows = []
        current_row = {
            "page": 1,
            "transaction_date": "",
            "valuta_date": "",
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
                if "Date" in line:
                    table_head_visited = True
                    continue

                if not table_head_visited:
                    continue

                # detect beginning of row, marked by date
                row_date = re.search(r"(\d{2}\/\d{2})\s+", line, flags=re.IGNORECASE)
                if row_date:
                    # append last row
                    if len(current_row["transaction_date"]) > 3:
                        rows.append({k: v.strip() for k, v in current_row.items()})

                    # detect beginning of row
                    line_clean = re.sub(r"\s{6,}", "\t", line).split("\t")

                    # special SALDO AWAL
                    if line_clean[1].upper() == "SALDO AWAL":
                        current_row = {
                            "page": str(page_num + 1),
                            "transaction_date": line_clean[0],
                            "valuta_date": "",
                            "description": line_clean[1],
                            "amount": "",
                            "flag": "",
                            "balance": line_clean[2],
                        }
                        continue

                    # special SALDO AWAL
                    if line_clean[2].upper() == "BIAYA ADM -":
                        current_row = {
                            "page": str(page_num + 1),
                            "transaction_date": line_clean[0],
                            "valuta_date": line_clean[1],
                            "description": line_clean[2],
                            "amount": line_clean[3],
                            "flag": line_clean[4],
                            "balance": line_clean[5],
                        }
                        continue

                    # new row
                    current_row = {
                        "page": str(page_num + 1),
                        "transaction_date": line_clean[0],
                        "valuta_date": line_clean[1],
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

                # reached the end of page
                if "Saldo Awal" in line:
                    break

                # continue from previous row
                current_row["description"] += "\n" + line.strip()

        # append last row
        rows.append({k: v.strip() for k, v in current_row.items()})

        # create DataFrame
        df = pd.DataFrame(rows)

        # parse numbers
        df["page"] = df["page"].astype(int)
        df["amount"] = df["amount"].str.replace(",", "").astype(float, errors="ignore")
        df["balance"] = (
            df["balance"].str.replace(",", "").astype(float, errors="ignore")
        )

        return df
