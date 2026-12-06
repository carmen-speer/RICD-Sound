"""Inspect outside advice sources and list RAM Legacy panel stocks.

Read labels, identifiers, years and measurement-field presence only.
Never retain, report or compare measurement values.
Never access adviceSentence.
No stock matching is performed.

Output: data/field_check/advice_sources_check.json
Run: python src/sound_field_check_3.py
"""

import csv
import json
import platform
import re
import shutil
import tempfile
import zipfile

from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import openpyxl

from sound_field_check import (
    RECORD_ID,
    API_URL,
    ARCHIVE_NAME,
    EXPECTED_MD5,
    FALLBACK_URL,
    get_json,
    download,
    calculate_md5,
)


ROOT = Path(__file__).resolve().parent.parent

OUTPUT = ROOT / "data/field_check/advice_sources_check.json"
COVERAGE = ROOT / "data/field_check/ram_legacy_coverage.json"

ICES_URL = "https://asd.ices.dk/api/getAdviceViewRecord"
ICES_YEARS = range(1990, 2028)

ICES_LABEL_FIELDS = (
    "adviceKey",
    "stockCode",
    "assessmentYear",
    "adviceApplicableFrom",
    "adviceApplicableUntil",
    "adviceStatus",
    "adviceType",
    "adviceCategory",
    "adviceRequester",
    "adviceValueUnit",
    "adviceComponent",
    "stockComponent",
    "managementAlignment",
)

ICES_VALUE_FIELDS = (
    "adviceValue",
    "adviceValueLowerRange",
    "adviceValueUpperRange",
    "wantedCatch",
)

ICES_STOCK_LABEL_FIELDS = (
    "adviceStatus",
    "adviceType",
    "adviceCategory",
    "adviceRequester",
    "adviceValueUnit",
)

ALASKA_FILES = {
    "goa": (
        "https://www.fisheries.noaa.gov/s3/2025-06/"
        "goa-historic-akro.csv"
    ),
    "bsai": (
        "https://www.fisheries.noaa.gov/s3/2025-06/"
        "bsai-historic-akro.csv"
    ),
}

ALASKA_LABEL_FIELDS = (
    "YEAR",
    "SPECIES_GROUP_LABEL",
    "AREA_LABEL",
    "FMP_AREA_CODE",
)

ALASKA_VALUE_FIELDS = (
    "OVERFISHING_LEVEL",
    "ACCEPTABLE_BIOLOGICAL_CATCH",
    "TOTAL_ALLOWABLE_CATCH",
)

ALASKA_COLUMNS = (
    "YEAR",
    "SPECIES_GROUP_LABEL",
    "AREA_LABEL",
    "OVERFISHING_LEVEL",
    "ACCEPTABLE_BIOLOGICAL_CATCH",
    "TOTAL_ALLOWABLE_CATCH",
    "FMP_AREA_CODE",
)

RAM_WORKBOOK_SUFFIX = "(assessment data only).xlsx"

RAM_STOCK_COLUMNS = (
    "stockid",
    "stocklong",
    "scientificname",
    "commonname",
    "region",
    "areaid",
)


def missing(value):
    return value is None or (
        isinstance(value, str) and not value.strip()
    )


def integer_year(value):
    if isinstance(value, bool):
        return None

    if isinstance(value, int):
        return value

    if isinstance(value, float):
        return int(value) if value.is_integer() else None

    if isinstance(value, str):
        text = value.strip()

        if re.fullmatch(r"[+-]?[0-9]+", text):
            return int(text)

    return None


def applicable_year(value):
    if not isinstance(value, str):
        return None

    prefix = value[:4]

    if len(prefix) == 4 and prefix.isdigit():
        return int(prefix)

    return None


def label_key(value):
    """Preserve raw label types in distinct-label counts."""
    return (
        type(value).__name__,
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            default=str,
        ),
    )


def count_labels(records, fields):
    output = {}

    for field in fields:
        counts = Counter()
        labels = {}

        for record in records:
            label = record[field]
            key = label_key(label)

            counts[key] += 1
            labels[key] = label

        output[field] = [
            {
                "label": labels[key],
                "count": counts[key],
            }
            for key in sorted(counts)
        ]

    return output


def ices_field_filled(record, field):
    """Inspect presence only; do not retain the field value."""
    return (
        record.get(field) is not None
        and record.get(field) != ""
    )


def sanitize_ices_record(record):
    """Retain only permitted labels and Boolean presence flags."""
    clean = {
        field: record.get(field)
        for field in ICES_LABEL_FIELDS
    }

    clean["value_fields_filled"] = {
        field: ices_field_filled(record, field)
        for field in ICES_VALUE_FIELDS
    }

    return clean


def differing_ices_fields(first, later):
    differences = set()

    for field in ICES_LABEL_FIELDS:
        if label_key(first[field]) != label_key(later[field]):
            differences.add(field)

    for field in ICES_VALUE_FIELDS:
        if (
            first["value_fields_filled"][field]
            != later["value_fields_filled"][field]
        ):
            differences.add(f"{field}_filled")

    return differences


def summarize_ices(
    unique_records,
    stock_requested_years,
    discrepancies,
    output,
    problems,
):
    records = list(unique_records.values())

    by_stock = defaultdict(list)
    stock_labels = {}

    unreadable_assessment_years = 0
    missing_stock_codes = 0

    for record in records:
        stock_code = record["stockCode"]

        if integer_year(record["assessmentYear"]) is None:
            unreadable_assessment_years += 1

        if missing(stock_code):
            missing_stock_codes += 1
            continue

        key = label_key(stock_code)

        by_stock[key].append(record)
        stock_labels[key] = stock_code

    if unreadable_assessment_years:
        problems.append(
            "ICES contains "
            f"{unreadable_assessment_years} distinct advice "
            "records with unreadable assessmentYear."
        )

    if missing_stock_codes:
        problems.append(
            "ICES contains "
            f"{missing_stock_codes} distinct advice records "
            "without stockCode."
        )

    all_stock_keys = (
        set(by_stock) | set(stock_requested_years)
    )

    stocks = []

    for key in sorted(all_stock_keys):
        stock_records = by_stock.get(key, [])

        assessment_years = [
            year
            for record in stock_records
            if (
                year := integer_year(
                    record["assessmentYear"]
                )
            ) is not None
        ]

        applicable_years = [
            year
            for record in stock_records
            if (
                year := applicable_year(
                    record["adviceApplicableFrom"]
                )
            ) is not None
        ]

        stock_code = stock_labels.get(key)

        if stock_code is None:
            stock_code = json.loads(key[1])

        stocks.append(
            {
                "stockCode": stock_code,
                "distinct_adviceKey_count": len(stock_records),
                "requested_years": sorted(
                    stock_requested_years.get(key, set())
                ),
                "first_assessment_year": min(
                    assessment_years, default=None
                ),
                "last_assessment_year": max(
                    assessment_years, default=None
                ),
                "first_applicable_from_year": min(
                    applicable_years, default=None
                ),
                "last_applicable_from_year": max(
                    applicable_years, default=None
                ),
                "adviceValue_filled_count": sum(
                    record["value_fields_filled"]["adviceValue"]
                    for record in stock_records
                ),
                "value_field_filled_counts": {
                    field: sum(
                        record["value_fields_filled"][field]
                        for record in stock_records
                    )
                    for field in ICES_VALUE_FIELDS
                },
                "label_counts": count_labels(
                    stock_records,
                    ICES_STOCK_LABEL_FIELDS,
                ),
            }
        )

    discrepancy_field_counts = Counter()

    for fields in discrepancies.values():
        discrepancy_field_counts.update(fields)

    sorted_discrepancies = sorted(discrepancies)

    for key in sorted_discrepancies[:20]:
        advice_key = unique_records[key]["adviceKey"]
        fields = ", ".join(sorted(discrepancies[key]))

        problems.append(
            f"ICES duplicate adviceKey {advice_key!r} "
            f"differs in fields: {fields}. "
            "First occurrence retained."
        )

    unlisted = max(0, len(discrepancies) - 20)

    if unlisted:
        problems.append(
            f"ICES has {unlisted} additional discrepant "
            "adviceKeys not individually listed."
        )

    output["stocks"] = stocks

    output["summary"] = {
        "distinct_adviceKey_count": len(unique_records),
        "distinct_stockCode_count": len(all_stock_keys),
        "records_per_requested_year": output["requested_years"],
        "label_counts": count_labels(
            records,
            tuple(
                field
                for field in ICES_LABEL_FIELDS
                if field not in ("adviceKey", "stockCode")
            ),
        ),
        "value_field_filled_counts": {
            field: sum(
                record["value_fields_filled"][field]
                for record in records
            )
            for field in ICES_VALUE_FIELDS
        },
        "duplicate_discrepancies": {
            "distinct_discrepant_adviceKey_count": len(
                discrepancies
            ),
            "field_counts": dict(
                sorted(discrepancy_field_counts.items())
            ),
            "adviceKeys_listed_in_problems": min(
                20, len(discrepancies)
            ),
            "additional_adviceKey_count": unlisted,
        },
    }


def inspect_ices(output, problems):
    unique_records = {}
    stock_requested_years = defaultdict(set)
    discrepancies = defaultdict(set)

    consecutive_failures = 0
    successful_years = 0

    output["stopped_early"] = False
    output["requested_years"] = []
    output["stocks"] = []
    output["summary"] = {}

    for year in ICES_YEARS:
        if output["stopped_early"]:
            output["requested_years"].append(
                {
                    "year": year,
                    "status": "not_requested",
                    "success": None,
                    "record_count": None,
                }
            )
            continue

        url = f"{ICES_URL}?year={year}"

        try:
            response = get_json(url)

            if not isinstance(response, list):
                raise ValueError(
                    "Expected a JSON list of advice records."
                )

        except Exception as exc:
            consecutive_failures += 1

            output["requested_years"].append(
                {
                    "year": year,
                    "status": "failed",
                    "success": False,
                    "record_count": None,
                }
            )

            problems.append(
                f"ICES request for {year} failed: "
                f"{type(exc).__name__}: {exc}"
            )

            if consecutive_failures >= 2:
                output["stopped_early"] = True

                problems.append(
                    "ICES stopped early after two consecutive "
                    "requested years failed. Remaining years "
                    "were not requested."
                )

            continue

        consecutive_failures = 0
        successful_years += 1

        output["requested_years"].append(
            {
                "year": year,
                "status": "succeeded",
                "success": True,
                "record_count": len(response),
            }
        )

        invalid_records = 0
        missing_keys = 0

        for raw_record in response:
            if not isinstance(raw_record, dict):
                invalid_records += 1
                continue

            record = sanitize_ices_record(raw_record)

            advice_key = record["adviceKey"]
            stock_code = record["stockCode"]

            if not missing(stock_code):
                stock_requested_years[
                    label_key(stock_code)
                ].add(year)

            if missing(advice_key):
                missing_keys += 1
                continue

            key = label_key(advice_key)

            if key not in unique_records:
                unique_records[key] = record
                continue

            differences = differing_ices_fields(
                unique_records[key],
                record,
            )

            if differences:
                discrepancies[key].update(differences)

        # Release the unsanitized response before the next request.
        del response

        if invalid_records:
            problems.append(
                f"ICES request for {year} returned "
                f"{invalid_records} non-object records."
            )

        if missing_keys:
            problems.append(
                f"ICES request for {year} returned "
                f"{missing_keys} records without adviceKey; "
                "excluded from distinct-adviceKey totals."
            )

    summarize_ices(
        unique_records,
        stock_requested_years,
        discrepancies,
        output,
        problems,
    )

    output["successful_year_count"] = successful_years
    output["success"] = successful_years > 0

    return output["success"]


def alaska_field_filled(row, positions, field):
    """Return only whether the permitted value field is filled."""
    index = positions.get(field)

    return (
        index is not None
        and index < len(row)
        and bool(row[index].strip())
    )


def inspect_alaska_file(
    file_id,
    url,
    temp_dir,
    output,
    problems,
):
    local_path = temp_dir / f"{file_id}.csv"

    output.update(
        {
            "url": url,
            "success": False,
            "md5": None,
            "size_bytes": None,
            "data_row_count": 0,
            "first_year": None,
            "last_year": None,
            "groups": [],
        }
    )

    try:
        download(url, local_path)

        output["md5"] = calculate_md5(local_path)
        output["size_bytes"] = local_path.stat().st_size

        groups = {}
        all_years = set()
        invalid_years = 0
        irregular_rows = 0

        with local_path.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as source:
            reader = csv.reader(source)
            raw_header = next(reader, None)

            if raw_header is None:
                problems.append(
                    f"Alaska {file_id}: CSV header missing."
                )
                return False

            header = [
                name.strip()
                for name in raw_header
            ]

            output["header"] = header

            positions = {}

            for index, name in enumerate(header):
                if name not in ALASKA_COLUMNS:
                    problems.append(
                        f"Alaska {file_id}: extra column "
                        f"{name!r}."
                    )
                    continue

                if name in positions:
                    problems.append(
                        f"Alaska {file_id}: duplicate column "
                        f"{name!r}; first occurrence used."
                    )
                    continue

                positions[name] = index

            for name in ALASKA_COLUMNS:
                if name not in positions:
                    problems.append(
                        f"Alaska {file_id}: missing column "
                        f"{name}."
                    )

            def read_label(row, field):
                index = positions.get(field)

                if index is None or index >= len(row):
                    return None

                return row[index]

            for row in reader:
                if not row:
                    continue

                output["data_row_count"] += 1

                if len(row) != len(header):
                    irregular_rows += 1

                year = integer_year(
                    read_label(row, "YEAR")
                )

                species = read_label(
                    row, "SPECIES_GROUP_LABEL"
                )
                area = read_label(row, "AREA_LABEL")
                fmp = read_label(row, "FMP_AREA_CODE")

                key = (species, area, fmp)

                if key not in groups:
                    groups[key] = {
                        "years": set(),
                        "ofl_years": set(),
                        "abc_years": set(),
                        "tac_years": set(),
                        "both_years": set(),
                    }

                group = groups[key]

                ofl_filled = alaska_field_filled(
                    row,
                    positions,
                    "OVERFISHING_LEVEL",
                )

                abc_filled = alaska_field_filled(
                    row,
                    positions,
                    "ACCEPTABLE_BIOLOGICAL_CATCH",
                )

                tac_filled = alaska_field_filled(
                    row,
                    positions,
                    "TOTAL_ALLOWABLE_CATCH",
                )

                if year is None:
                    invalid_years += 1
                    continue

                all_years.add(year)
                group["years"].add(year)

                if ofl_filled:
                    group["ofl_years"].add(year)

                if abc_filled:
                    group["abc_years"].add(year)

                if tac_filled:
                    group["tac_years"].add(year)

                if abc_filled and tac_filled:
                    group["both_years"].add(year)

        if invalid_years:
            problems.append(
                f"Alaska {file_id}: {invalid_years} rows "
                "with unreadable YEAR."
            )

        if irregular_rows:
            problems.append(
                f"Alaska {file_id}: {irregular_rows} rows "
                "with a different field count from the header."
            )

        output["first_year"] = min(
            all_years, default=None
        )

        output["last_year"] = max(
            all_years, default=None
        )

        for key in sorted(
            groups,
            key=lambda item: tuple(
                "" if value is None else str(value)
                for value in item
            ),
        ):
            species, area, fmp = key
            group = groups[key]

            output["groups"].append(
                {
                    "file": file_id,
                    "SPECIES_GROUP_LABEL": species,
                    "AREA_LABEL": area,
                    "FMP_AREA_CODE": fmp,
                    "years": sorted(group["years"]),
                    "years_with_ofl_filled": len(
                        group["ofl_years"]
                    ),
                    "years_with_abc_filled": len(
                        group["abc_years"]
                    ),
                    "years_with_tac_filled": len(
                        group["tac_years"]
                    ),
                    "years_with_both_filled": len(
                        group["both_years"]
                    ),
                }
            )

        output["success"] = True
        return True

    except Exception as exc:
        problems.append(
            f"Alaska {file_id} check failed: "
            f"{type(exc).__name__}: {exc}"
        )
        return False

    finally:
        local_path.unlink(missing_ok=True)


def inspect_alaska(output, problems):
    output["files"] = {}

    successes = 0

    with tempfile.TemporaryDirectory() as directory:
        temp_dir = Path(directory)

        for file_id, url in ALASKA_FILES.items():
            file_output = {}
            output["files"][file_id] = file_output

            if inspect_alaska_file(
                file_id,
                url,
                temp_dir,
                file_output,
                problems,
            ):
                successes += 1

    output["successful_file_count"] = successes
    output["success"] = successes > 0

    return output["success"]


def read_coverage_panel(problems):
    with COVERAGE.open("r", encoding="utf-8") as source:
        coverage = json.load(source)

    stocks = coverage.get("stocks")

    if not isinstance(stocks, list):
        raise ValueError(
            "Task 2 coverage file has no stock list."
        )

    panel = {}

    for stock in stocks:
        overlap = stock.get("status_overlap") or {}

        pair_count = overlap.get(
            "overlapping_assessment_pairs", 0
        )

        if pair_count < 1:
            continue

        stockid = stock.get("stockid")

        if missing(stockid):
            problems.append(
                "Task 2 coverage contains a qualifying "
                "panel entry without stockid."
            )
            continue

        if stockid in panel:
            problems.append(
                f"Duplicate panel stockid {stockid!r} "
                "in Task 2 coverage; first occurrence used."
            )
            continue

        limit_count = (
            stock.get("reading_groups", {})
            .get("limit", {})
            .get("assessment_count")
        )

        joint_years = (
            stock.get("joint_coverage", {})
            .get("limit_advised_years")
        )

        if limit_count is None:
            problems.append(
                f"Panel stock {stockid!r}: missing "
                "reading_groups.limit.assessment_count "
                "in Task 2 coverage."
            )

        if joint_years is None:
            problems.append(
                f"Panel stock {stockid!r}: missing "
                "joint_coverage.limit_advised_years "
                "in Task 2 coverage."
            )

        panel[stockid] = {
            "reading_groups": {
                "limit": {
                    "assessment_count": limit_count,
                },
            },
            "joint_coverage": {
                "limit_advised_years": joint_years,
            },
        }

    return panel


def ram_download_url(output, problems):
    try:
        record = get_json(API_URL)

    except Exception as exc:
        problems.append(
            "RAM Legacy record request failed: "
            f"{type(exc).__name__}: {exc}"
        )

        output["download_route"] = "fallback"
        output["download_url"] = FALLBACK_URL

        return FALLBACK_URL

    if record is None:
        problems.append(
            "RAM Legacy record request returned no record."
        )

        output["download_route"] = "fallback"
        output["download_url"] = FALLBACK_URL

        return FALLBACK_URL

    archive_file = next(
        (
            item
            for item in record.get("files", [])
            if item.get("key") == ARCHIVE_NAME
        ),
        None,
    )

    if archive_file is None:
        problems.append(
            f"RAM Legacy archive {ARCHIVE_NAME!r} "
            "was not found in the Zenodo record."
        )
        return None

    links = archive_file.get("links", {})
    url = links.get("content") or links.get("self")

    if not url:
        problems.append(
            "RAM Legacy archive has no API download link."
        )
        return None

    output["download_route"] = "api"
    output["download_url"] = url

    return url


def read_ram_stock_sheet(workbook, panel, output, problems):
    if "stock" not in workbook.sheetnames:
        problems.append(
            "RAM Legacy workbook has no stock sheet."
        )
        return False

    sheet = workbook["stock"]

    sheet.reset_dimensions()
    rows = sheet.iter_rows(values_only=True)
    header = next(rows, None)

    if header is None:
        problems.append(
            "RAM Legacy stock sheet has no header."
        )
        return False

    positions = {}

    for index, name in enumerate(header):
        if not isinstance(name, str):
            continue

        normalized = name.casefold()

        if normalized not in RAM_STOCK_COLUMNS:
            continue

        if normalized in positions:
            problems.append(
                f"RAM Legacy stock sheet has duplicate "
                f"column {normalized}; first occurrence used."
            )
            continue

        positions[normalized] = index

    for column in RAM_STOCK_COLUMNS:
        if column not in positions:
            problems.append(
                f"RAM Legacy stock sheet missing "
                f"column {column}."
            )

    if "stockid" not in positions:
        return False

    stock_records = {}
    duplicates = 0

    for row in rows:
        stock_index = positions["stockid"]

        stockid = (
            row[stock_index]
            if stock_index < len(row)
            else None
        )

        if stockid not in panel:
            continue

        if stockid in stock_records:
            duplicates += 1
            continue

        stock_records[stockid] = {
            column: (
                row[positions[column]]
                if column in positions
                and positions[column] < len(row)
                else None
            )
            for column in RAM_STOCK_COLUMNS
        }

    if duplicates:
        problems.append(
            f"RAM Legacy stock sheet has {duplicates} "
            "duplicate panel stockid rows; "
            "first occurrence used."
        )

    missing_panel_stocks = 0

    for stockid in sorted(panel, key=str):
        if stockid in stock_records:
            entry = stock_records[stockid]

        else:
            missing_panel_stocks += 1

            problems.append(
                f"Panel stock {stockid!r} not found "
                "in RAM Legacy stock sheet."
            )

            entry = {
                column: None
                for column in RAM_STOCK_COLUMNS
            }

            entry["stockid"] = stockid

        entry.update(panel[stockid])
        output["stocks"].append(entry)

    output["panel_stock_count"] = len(panel)
    output["stocks_found_in_workbook"] = len(stock_records)
    output["stocks_missing_from_workbook"] = (
        missing_panel_stocks
    )

    return True


def inspect_ram_panel(output, run, problems):
    output.update(
        {
            "success": False,
            "record_id": RECORD_ID,
            "doi": "10.5281/zenodo.14043031",
            "api_url": API_URL,
            "archive_name": ARCHIVE_NAME,
            "expected_md5": EXPECTED_MD5,
            "download_url": None,
            "download_route": None,
            "workbook_path": None,
            "coverage_file": (
                "data/field_check/ram_legacy_coverage.json"
            ),
            "panel_stock_count": None,
            "stocks": [],
        }
    )

    panel = read_coverage_panel(problems)

    output["panel_stock_count"] = len(panel)

    url = ram_download_url(output, problems)

    if url is None:
        return False

    with tempfile.TemporaryDirectory() as directory:
        temp_dir = Path(directory)
        archive_path = temp_dir / "ram_legacy.zip"

        download(url, archive_path)

        found_md5 = calculate_md5(archive_path)
        run["ram_md5_found"] = found_md5

        if found_md5 != EXPECTED_MD5:
            problems.append(
                f"RAM Legacy MD5 mismatch: "
                f"expected {EXPECTED_MD5}, "
                f"found {found_md5}. Inspection stopped."
            )
            return False

        with zipfile.ZipFile(archive_path) as archive:
            matches = [
                member
                for member in archive.infolist()
                if not member.is_dir()
                and member.filename.endswith(
                    RAM_WORKBOOK_SUFFIX
                )
            ]

            if len(matches) != 1:
                problems.append(
                    f"RAM Legacy archive contains "
                    f"{len(matches)} workbooks ending with "
                    f"{RAM_WORKBOOK_SUFFIX!r}; "
                    "a unique match is required."
                )
                return False

            member = matches[0]
            output["workbook_path"] = member.filename

            local_path = temp_dir / "assessment_data.xlsx"

            with archive.open(member) as source:
                with local_path.open("wb") as destination:
                    shutil.copyfileobj(
                        source,
                        destination,
                        length=1024 * 1024,
                    )

            workbook = openpyxl.load_workbook(
                local_path,
                read_only=True,
                data_only=True,
                keep_links=False,
            )

            try:
                success = read_ram_stock_sheet(
                    workbook,
                    panel,
                    output,
                    problems,
                )

            finally:
                workbook.close()

    output["success"] = success

    return success


def main():
    result = {
        "run": {
            "utc_time": datetime.now(
                timezone.utc
            ).isoformat(),
            "python_version": platform.python_version(),
            "openpyxl_version": openpyxl.__version__,
            "ram_md5_found": None,
        },
        "ices": {
            "success": False,
        },
        "alaska": {
            "success": False,
        },
        "ram_panel": {
            "success": False,
        },
        "problems": [],
    }

    problems = result["problems"]

    alaska_success = False
    ram_success = False
    ices_success = False

    try:
        # Source B first: Alaska.
        try:
            alaska_success = inspect_alaska(
                result["alaska"],
                problems,
            )

        except Exception as exc:
            problems.append(
                f"Alaska source failed: "
                f"{type(exc).__name__}: {exc}"
            )

        # RAM Legacy archive and panel second.
        try:
            ram_success = inspect_ram_panel(
                result["ram_panel"],
                result["run"],
                problems,
            )

        except Exception as exc:
            problems.append(
                f"RAM Legacy panel check failed: "
                f"{type(exc).__name__}: {exc}"
            )

        # Source A last: ICES.
        try:
            ices_success = inspect_ices(
                result["ices"],
                problems,
            )

        except Exception as exc:
            problems.append(
                f"ICES source failed: "
                f"{type(exc).__name__}: {exc}"
            )

        if not ram_success:
            problems.append(
                "RAM Legacy archive or panel could not be read."
            )

        if not alaska_success and not ices_success:
            problems.append(
                "Both outside advice sources failed entirely."
            )

        if not ram_success:
            return 1

        if not alaska_success and not ices_success:
            return 1

        return 0

    finally:
        OUTPUT.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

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
