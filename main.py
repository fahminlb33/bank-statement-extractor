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

import pprint
import getpass
import pathlib
import argparse

from pypdf import PdfReader

from extractors import (
    BaseExtractor,
    BCAExtractor,
    BankJagoExtractor,
    BankMandiriExtractor,
)


# get password from CLI
# source: https://gist.github.com/namnv609/f462c194e80ed4048cd2
class Password(argparse.Action):
    def __call__(self, parser, namespace, values, option_string):
        if values is None:
            values = getpass.getpass()

        setattr(namespace, self.dest, values)


EXTRACTOR_BACKEND: dict[str, BaseExtractor] = {
    "bca": BCAExtractor,
    "jago": BankJagoExtractor,
    "mandiri": BankMandiriExtractor,
}


def main(args):
    # load PDF
    reader = PdfReader(args.file_path)
    if args.password and not reader.decrypt(args.password):
        print("The provided password is invalid!")
        exit(-1)

    # check if PDF is readable
    # BCA for example, sets the is_encrypted to true
    # but the data extraction itself is not restricted
    # therefore, checking for is_encrypted is unreliable
    try:
        _ = reader.pages[0]
    except Exception:
        print("The provided PDF file require a password to be read!")
        exit(-1)

    # autodetect format
    extractor: BaseExtractor | None = None
    if args.bank_name == "autodetect":
        for k, v in EXTRACTOR_BACKEND.items():
            extractor = v()
            if extractor.detect_layout(reader):
                print(f"Using '{k}' backend for extraction")
                break
    else:
        if extractor_cls := EXTRACTOR_BACKEND.get(args.bank_name, None):
            extractor = extractor_cls()

    # check if we have the extractor
    if extractor is None:
        print("No backend is available for this PDF format")
        exit(-2)

    # extract metadata
    metadata = extractor.extract_metadata(reader)
    print("\n----- METADATA ----------------------------")
    pprint.pprint(metadata)

    df = extractor.extract_table(reader)
    print("\n----- DATA --------------------------------")
    print(df.head())

    # save parsed data
    if args.output_path:
        df.to_excel(args.output_path)
    else:
        save_path = pathlib.Path(args.file_path)
        save_path = save_path.parent / f"{save_path.stem}.xlsx"
        df.to_excel(save_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file_path", type=str, help="Bank statement PDF file path")
    parser.add_argument(
        "-o", type=str, dest="output_path", help="Save parsed data to Excel file"
    )
    parser.add_argument(
        "-b",
        type=str,
        dest="bank_name",
        help="Bank name to select extraction backend",
        default="autodetect",
        choices=["autodetect", "bca", "mandiri", "jago"],
    )
    parser.add_argument(
        "-p",
        dest="password",
        help="Enter your password",
        action=Password,
        nargs="?",
    )

    main(parser.parse_args())
