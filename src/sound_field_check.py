"""Inspect RAM Legacy archive structure, headers and permitted lookup counts.

Measurement values are not accessed or reported by the application.
Openpyxl may parse cells internally during read-only iteration.

Output: data/field_check/ram_legacy_field_check.json
Run: python src/sound_field_check.py
"""

import hashlib
import json
import platform
import shutil
import tempfile
import time
import zipfile

from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

import openpyxl


ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "data/field_check/ram_legacy_field_check.json"

RECORD_ID = 14043031
API_URL = f"https://zenodo.org/api/records/{RECORD_ID}"
ARCHIVE_NAME = "RAMLDB v4.66.zip"
EXPECTED_MD5 = "ed6d7cd3f7da1fdcbc60015c3d65014b"
FALLBACK_URL = (
    "https://zenodo.org/records/14043031/files/"
    "RAMLDB%20v4.66.zip?download=1"
)

TIMEOUT = 120
USER_AGENT = "Mozilla/5.0 (compatible; RICD-Sound/1.0)"
RETRIES = 4
RETRY_DELAYS = (15, 30, 60, 120)

TARGET_COLUMNS = (
    "stockid",
    "tsid",
    "assessyear",
    "assessid",
)


def request(url):
    return Request(
        url,
        headers={"User-Agent": USER_AGENT},
    )


def get_json(url):
    for attempt in range(RETRIES + 1):
        try:
            with urlopen(
                request(url), timeout=TIMEOUT
            ) as response:
                return json.load(response)
        except Exception:
            if attempt == RETRIES:
                raise
            time.sleep(RETRY_DELAYS[attempt])


def download(url, destination):
    for attempt in range(RETRIES + 1):
        try:
            with urlopen(
                request(url), timeout=TIMEOUT
            ) as response:
                with destination.open("wb") as output:
                    shutil.copyfileobj(
                        response, output, length=1024 * 1024
                    )
            return
        except Exception:
            destination.unlink(missing_ok=True)
            if attempt == RETRIES:
                raise
            time.sleep(RETRY_DELAYS[attempt])


def calculate_md5(path):
    digest = hashlib.md5()
    with path.open("rb") as source:
        for chunk in iter(
            lambda: source.read(1024 * 1024), b""
        ):
            digest.update(chunk)
    return digest.hexdigest()


def json_value(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def sort_key(value):
    if isinstance(value, (int, float)):
        return (0, value)
    if isinstance(value, (datetime, date)):
        return (1, value.isoformat())
    return (2, str(value))


def inspect_versions(record, result):
    url = record.get("links", {}).get("versions")

    if not url:
        result["problems"].append(
            "The Zenodo record has no versions endpoint."
        )
        return

    seen_pages = set()
    seen_records = set()

    while url:
        if url in seen_pages:
            result["problems"].append(
                "Zenodo versions pagination repeated a page."
            )
            break

        seen_pages.add(url)

        try:
            page = get_json(url)
        except Exception as exc:
            result["problems"].append(
                f"Could not retrieve Zenodo versions: {exc}"
            )
            break

        records = page.get("hits", {}).get("hits")

        if records is None:
            result["problems"].append(
                "Zenodo versions response contained no record list."
            )
            break

        for version in records:
            version_id = version.get("id")

            if version_id in seen_records:
                continue

            seen_records.add(version_id)
            metadata = version.get("metadata", {})
            files = version.get("files")

            if files is None and version_id is not None:
                try:
                    detail = get_json(
                        f"https://zenodo.org/api/records/{version_id}"
                    )
                    files = detail.get("files")
                except Exception as exc:
                    result["problems"].append(
                        f"Could not retrieve file names for "
                        f"Zenodo record {version_id}: {exc}"
                    )

            if files is None:
                result["problems"].append(
                    f"File list not found for Zenodo "
                    f"record {version_id}."
                )

            result["zenodo_versions"].append(
                {
                    "version": metadata.get("version"),
                    "record_id": version_id,
                    "publication_date": metadata.get(
                        "publication_date"
                    ),
                    "file_names": (
                        [item.get("key") for item in files]
                        if files is not None
                        else None
                    ),
                }
            )

        url = page.get("links", {}).get("next")


def inspect_sheet(sheet, workbook_path, result, found_columns):
    location = f"{workbook_path} / {sheet.title}"

    sheet_info = {
        "sheet_name": sheet.title,
        "headers": [],
        "data_rows": 0,
    }

    counts = {
        "workbook": workbook_path,
        "sheet": sheet.title,
    }

    try:
        sheet_info["declared_dimensions"] = (
            sheet.calculate_dimension()
        )
    except Exception:
        sheet_info["declared_dimensions"] = None

    # Do not rely on potentially inaccurate worksheet dimensions.
    sheet.reset_dimensions()

    rows = sheet.iter_rows(values_only=True)
    header = next(rows, None)

    if header is None:
        result["problems"].append(
            f"No header row found in {location}."
        )
        return sheet_info

    sheet_info["headers"] = [
        json_value(value) for value in header
    ]

    positions = {}

    for index, name in enumerate(header):
        if not isinstance(name, str):
            continue

        normalized = name.casefold()

        if normalized not in TARGET_COLUMNS:
            continue

        found_columns.add(normalized)

        if normalized in positions:
            result["problems"].append(
                f"Duplicate column {normalized} in {location}; "
                "the first occurrence is used."
            )
        else:
            positions[normalized] = index

    has_stock = "stockid" in positions
    has_ts = "tsid" in positions and has_stock
    has_year = "assessyear" in positions
    has_assess = "assessid" in positions and has_stock

    metrics_sheet = "metrics" in sheet.title.casefold()

    stocks = set()
    ts_rows = Counter()
    ts_stocks = defaultdict(set)
    years = Counter()
    assessments = set()
    stock_assessments = defaultdict(set)
    metric_rows = []

    def permitted_value(row, column):
        index = positions[column]
        return row[index] if index < len(row) else None

    for row in rows:
        sheet_info["data_rows"] += 1

        if metrics_sheet:
            metric_rows.append(
                [json_value(value) for value in row]
            )

        stock = None

        if has_stock:
            stock = permitted_value(row, "stockid")

            if stock is not None:
                stocks.add(stock)

        if has_ts:
            tsid = permitted_value(row, "tsid")

            if tsid is not None:
                ts_rows[tsid] += 1

                if stock is not None:
                    ts_stocks[tsid].add(stock)

        if has_year:
            year = permitted_value(row, "assessyear")

            if year is not None:
                years[year] += 1

        if has_assess:
            assessid = permitted_value(row, "assessid")

            if assessid is not None:
                assessments.add(assessid)

                if stock is not None:
                    stock_assessments[stock].add(assessid)

    if metrics_sheet:
        sheet_info["metrics_rows"] = metric_rows

    if has_stock:
        counts["distinct_stockid_count"] = len(stocks)

    if has_ts:
        counts["tsid_counts"] = [
            {
                "tsid": json_value(tsid),
                "row_count": ts_rows[tsid],
                "distinct_stockid_count": len(ts_stocks[tsid]),
            }
            for tsid in sorted(ts_rows, key=sort_key)
        ]

    if has_year:
        counts["assessyear_counts"] = [
            {
                "assessyear": json_value(year),
                "row_count": years[year],
            }
            for year in sorted(years, key=sort_key)
        ]

    if has_assess:
        counts["distinct_assessid_count"] = len(assessments)
        counts["largest_assessid_count_per_stockid"] = max(
            (
                len(values)
                for values in stock_assessments.values()
            ),
            default=0,
        )

    if has_stock or has_ts or has_year or has_assess:
        result["allowed_counts"].append(counts)

    return sheet_info


def inspect_workbook(
    archive, member, temp_dir, result, found_columns
):
    workbook_info = {
        "path": member.filename,
        "sheet_names": [],
        "sheets": [],
    }

    result["workbooks"].append(workbook_info)
    local_path = temp_dir / "workbook.xlsx"

    try:
        with archive.open(member) as source:
            with local_path.open("wb") as destination:
                shutil.copyfileobj(
                    source, destination, length=1024 * 1024
                )

        workbook = openpyxl.load_workbook(
            local_path,
            read_only=True,
            data_only=True,
            keep_links=False,
        )

        try:
            workbook_info["sheet_names"] = workbook.sheetnames

            if not workbook.sheetnames:
                result["problems"].append(
                    f"No sheets found in {member.filename}."
                )

            for name in workbook.sheetnames:
                try:
                    sheet_info = inspect_sheet(
                        workbook[name],
                        member.filename,
                        result,
                        found_columns,
                    )
                    workbook_info["sheets"].append(sheet_info)
                except Exception as exc:
                    result["problems"].append(
                        f"Could not inspect sheet {name} in "
                        f"{member.filename}: "
                        f"{type(exc).__name__}."
                    )
        finally:
            workbook.close()

    except Exception as exc:
        result["problems"].append(
            f"Could not inspect workbook {member.filename}: "
            f"{type(exc).__name__}."
        )

    finally:
        local_path.unlink(missing_ok=True)


def inspect_archive(path, temp_dir, result):
    found_columns = set()

    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()

        result["archive_members"] = [
            {
                "path": member.filename,
                "uncompressed_size": member.file_size,
            }
            for member in members
        ]

        workbooks = [
            member
            for member in members
            if not member.is_dir()
            and member.filename.casefold().endswith(".xlsx")
        ]

        if not workbooks:
            result["problems"].append(
                "No .xlsx workbooks found in the archive."
            )

        for member in workbooks:
            inspect_workbook(
                archive,
                member,
                temp_dir,
                result,
                found_columns,
            )

    for column in TARGET_COLUMNS:
        if column not in found_columns:
            result["problems"].append(
                f"Column {column} was not found in any "
                "inspected worksheet header."
            )


def main():
    result = {
        "run": {
            "utc_time": datetime.now(timezone.utc).isoformat(),
            "zenodo_record_id": RECORD_ID,
            "md5_found": None,
            "python_version": platform.python_version(),
            "package_versions": {
                "openpyxl": openpyxl.__version__,
            },
        },
        "source": {
            "record_id": RECORD_ID,
            "doi": "10.5281/zenodo.14043031",
            "api_url": API_URL,
            "archive_name": ARCHIVE_NAME,
            "expected_md5": EXPECTED_MD5,
            "download_url": None,
            "download_route": None,
        },
        "archive_members": [],
        "workbooks": [],
        "allowed_counts": [],
        "zenodo_versions": [],
        "problems": [],
    }

    try:
        try:
            record = get_json(API_URL)
        except Exception as exc:
            record = None
            result["problems"].append(
                f"Zenodo record request failed: "
                f"{type(exc).__name__}: {exc}"
            )

        if record is None:
            download_url = FALLBACK_URL
            result["source"]["download_route"] = "fallback"
            result["problems"].append(
                "Zenodo versions not listed: record request failed."
            )
        else:
            files = record.get("files", [])

            archive_file = next(
                (
                    item
                    for item in files
                    if item.get("key") == ARCHIVE_NAME
                ),
                None,
            )

            if archive_file is None:
                result["problems"].append(
                    f"Archive {ARCHIVE_NAME} was not found "
                    "in the Zenodo record."
                )
                return 1

            links = archive_file.get("links", {})
            download_url = links.get("content") or links.get("self")

            if not download_url:
                result["problems"].append(
                    "The archive has no download link in "
                    "the Zenodo API response."
                )
                return 1

            result["source"]["download_route"] = "api"

        result["source"]["download_url"] = download_url

        with tempfile.TemporaryDirectory() as directory:
            temp_dir = Path(directory)
            archive_path = temp_dir / "ram_legacy.zip"

            download(download_url, archive_path)

            found_md5 = calculate_md5(archive_path)
            result["run"]["md5_found"] = found_md5

            if found_md5 != EXPECTED_MD5:
                result["problems"].append(
                    f"MD5 mismatch: expected {EXPECTED_MD5}, "
                    f"found {found_md5}. Inspection stopped."
                )
                return 1

            if record is not None:
                inspect_versions(record, result)

            inspect_archive(archive_path, temp_dir, result)

        return 0

    except Exception as exc:
        result["problems"].append(
            f"Field check failed: {type(exc).__name__}: {exc}"
        )
        return 1

    finally:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)

        with OUTPUT.open("w", encoding="utf-8") as output:
            json.dump(
                result,
                output,
                ensure_ascii=False,
                indent=2,
                default=str,
            )
            output.write("\n")


if __name__ == "__main__":
    raise SystemExit(main())
