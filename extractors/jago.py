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


class BankJagoExtractor(BaseExtractor):
    def detect_layout(self, reader):
        first_page = reader.pages[0].extract_text(extraction_mode="plain")

        return "www.jago.com" in first_page

    def extract_metadata(self, reader):
        first_page = reader.pages[0].extract_text(extraction_mode="layout")
        period = re.search(
            r"Laporan\s+Keuangan\s+Bulanan\s+(\w+)\s+(\d+)",
            first_page,
            flags=re.MULTILINE | re.IGNORECASE,
        )

        def extract_balance(pattern: str):
            value = re.search(
                pattern, first_page, flags=re.MULTILINE | re.IGNORECASE
            ).group(1)

            value = value.replace(".", "")
            value = value.replace(",", ".")
            return float(value)

        return {
            "period": f"{period.group(1)} {period.group(2)}",
            "balance_personal": extract_balance(
                r"Total\s+Saldo\s+Personal\s+([\d,.]+)"
            ),
            "balance_shared": extract_balance(r"Total\s+Saldo\s+Bersama\s+([\d,.]+)"),
            "current_shared": extract_balance(r"Saldo\s+akhir.+\s+([\d,.]+)"),
        }

    def extract_table(self, reader):
        rows = []
        current_pocket = ""
        for page_num, page in enumerate(reader.pages[1:]):
            contents = page.extract_text(extraction_mode="plain")

            # generate single row data
            def gen_record(c: str, current_pocket: str):
                accumulate_rows = []
                for line in c.split("\n"):
                    # parse date
                    row_date = re.search(
                        r"(\d{2})\s+(\w{3})\s+(\d{4})",
                        line,
                        flags=re.IGNORECASE | re.MULTILINE,
                    )

                    # parse pocket ID that is available before every table
                    if pocket_id := re.search(
                        r"ID\s+Kantong\s+(\d+)", line, flags=re.IGNORECASE
                    ):
                        current_pocket = pocket_id.group(1).strip()

                    # if this is a valid date, yield it or accumulate it
                    if row_date:
                        yield accumulate_rows, current_pocket

                        accumulate_rows.clear()
                        accumulate_rows.append(
                            f"{row_date.group(1)} {row_date.group(2)} {row_date.group(3)}"
                        )
                    else:
                        accumulate_rows.append(line)

            # parse single row data into structured data
            for lines, current_pocket in gen_record(contents, current_pocket):
                # check whether this is the correct start of row
                # by comparing the length of date and time
                if len(lines[0]) != 11 or len(lines[1]) != 5:
                    continue

                # determine the last good data from generator
                # sometimes the generator produces too much data
                # when the generator seeks data from the last page
                # it should be: <date> <time> <a bunch of description> <amount> <balance>
                # this if find the last two parts and returns the index
                last_idx = len(lines)
                for i in reversed(range(1, len(lines))):
                    a1 = (
                        re.search(r"([-+][\d.,]+)", lines[i - 1], flags=re.IGNORECASE)
                        is not None
                    )
                    a2 = (
                        re.search(r"([\d.,]+)", lines[i], flags=re.IGNORECASE)
                        is not None
                    )

                    if not a1 or not a2:
                        continue

                    last_idx = i
                    break

                # save
                rows.append(
                    {
                        "page": page_num + 2,
                        "pocket_id": current_pocket,
                        "date": lines[0],
                        "time": lines[1],
                        "description": " ".join(lines[2 : last_idx - 1]),
                        "amount": lines[last_idx - 1],
                        "balance": lines[last_idx],
                    }
                )

        # create DataFrame
        df = pd.DataFrame(rows)

        # clean the description
        # the "description" includes "Sumber/Tujuan", Rincian Transaksi, Catatan
        # the PDF structure is annoying so I don't bother separating them
        df["description"] = (
            df["description"]
            .str.replace(r"\s\s+", " ", regex=True)
            .str.replace(r"\t", " ", regex=True)
        )

        # parse numbers
        df["amount"] = (
            df["amount"]
            .str.replace("[.+]", "", regex=True)
            .str.replace(",", ".")
            .astype(float, errors="ignore")
        )
        df["balance"] = (
            df["balance"]
            .str.replace("[.+]", "", regex=True)
            .str.replace(",", ".")
            .astype(float, errors="ignore")
        )

        return df
