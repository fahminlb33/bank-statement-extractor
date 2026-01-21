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

from abc import ABC, abstractmethod

from pypdf import PdfReader
from pandas import DataFrame


class BaseExtractor(ABC):
    @abstractmethod
    def detect_layout(self, reader: PdfReader) -> bool:
        raise NotImplementedError()

    @abstractmethod
    def extract_metadata(self, reader: PdfReader) -> dict[str, str]:
        raise NotImplementedError()

    @abstractmethod
    def extract_table(self, reader: PdfReader) -> DataFrame:
        raise NotImplementedError()
