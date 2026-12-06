"""Check per-stock assessment and time-series coverage in RAM Legacy.

Read identifiers, labels and years only. Never access or retain
measurement values. Openpyxl may parse cells internally.

Output: data/field_check/ram_legacy_coverage.json
Run: python src/sound_field_check_2.py
"""

import json
import platform
import re
import shutil
import tempfile
import zipfile

from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import combinations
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
OUTPUT = ROOT / "data/field_check/ram_legacy_coverage.json"

WORKBOOK_SUFFIX = "(assessment data only).xlsx"

STOCK_COLUMNS = (
    "stockid",
    "region",
    "scientificname",
    "commonname",
)

ASSESSMENT_COLUMNS = (
    "assessid",
    "stockid",
    "assessyear",
    "assessmethod",
    "mostrecent",
)

TIMESERIES_COLUMNS = (
    "assessid",
    "stockid",
    "tsid",
    "tsyear",
)

READING_GROUPS = {
    "status": (
        "BdivBmsypref",
        "BdivBmsytouse",
        "SSBdivSSBmsy",
        "TBdivTBmsy",
    ),
    "limit": ("TAC",),
    "advised": ("Cadvised",),
    "paired_catch": ("Cpair",),
    "catch": ("TCbest", "TC", "TL"),
    "survey": (
        "survB",
        "survB_absolute",
        "survB_index",
    ),
    "cpue": (
        "CPUE",
        "CPUEstand",
        "CPUEraw",
        "CPUEsmooth",
    ),
    "effort": ("EFFORT",),
}


def missing(value):
    return value is None or (
        isinstance(value, str) and not value.strip()
    )


def selected_rows(sheet, columns, problems):
    """Yield only permitted columns from a worksheet."""
    sheet.reset_dimensions()
    rows = sheet.iter_rows(values_only=True)
    header = next(rows, None)

    if header is None:
        problems.append(
            f"No header row found in sheet {sheet.title}."
        )
        for column in columns:
            problems.append(
                f"Column {column} missing from sheet {sheet.title}."
            )
        return

    positions = {}

    for index, name in enumerate(header):
        if not isinstance(name, str):
            continue

        normalized = name.casefold()

        if normalized not in columns:
            continue

        if normalized in positions:
            problems.append(
                f"Duplicate column {normalized} in "
                f"sheet {sheet.title}; first occurrence used."
            )
        else:
            positions[normalized] = index

    for column in columns:
        if column not in positions:
            problems.append(
                f"Column {column} missing from sheet {sheet.title}."
            )

    for row in rows:
        yield {
            column: (
                row[positions[column]]
                if column in positions
                and positions[column] < len(row)
                else None
            )
            for column in columns
        }


def final_assessment_year(value):
    """Return the final four-digit year of an assessment span."""
    if missing(value) or isinstance(value, bool):
        return None

    if isinstance(value, float) and value.is_integer():
        value = int(value)

    text = str(value).strip()

    match = re.fullmatch(
        r"(?:[0-9]{4}\s*-\s*)?([0-9]{4})",
        text,
    )

    if match is None:
        return None

    return int(match.group(1))


def integer_series_year(value):
    """Accept integer years without rounding."""
    if missing(value) or isinstance(value, bool):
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


def series_family(tsid):
    if missing(tsid):
        return None

    family = str(tsid).split("-", 1)[0]
    return family if family else None


def read_stocks(workbook, problems):
    stocks = {}

    if "stock" not in workbook.sheetnames:
        problems.append("Sheet stock was not found.")
        return stocks

    missing_ids = 0
    duplicate_ids = 0

    for row in selected_rows(
        workbook["stock"], STOCK_COLUMNS, problems
    ):
        stockid = row["stockid"]

        if missing(stockid):
            missing_ids += 1
            continue

        if stockid in stocks:
            duplicate_ids += 1
            continue

        stocks[stockid] = {
            "stockid": stockid,
            "region": row["region"],
            "scientificname": row["scientificname"],
            "commonname": row["commonname"],
        }

    if missing_ids:
        problems.append(
            f"Sheet stock contains {missing_ids} rows "
            "with missing stockid."
        )

    if duplicate_ids:
        problems.append(
            f"Sheet stock contains {duplicate_ids} duplicate "
            "stockid rows; first occurrence used."
        )

    return stocks


def read_assessments(workbook, stocks, problems):
    assessments = defaultdict(dict)
    mostrecent_counts = Counter()
    mostrecent_values = {}

    if "assessment" not in workbook.sheetnames:
        problems.append("Sheet assessment was not found.")
        return assessments, []

    missing_ids = 0
    unknown_stocks = 0
    duplicate_ids = 0
    unreadable_years = 0

    for row in selected_rows(
        workbook["assessment"], ASSESSMENT_COLUMNS, problems
    ):
        raw = row["mostrecent"]

        # Preserve distinct raw value types in the counts.
        raw_key = (type(raw).__name__, raw)
        mostrecent_counts[raw_key] += 1
        mostrecent_values[raw_key] = raw

        stockid = row["stockid"]
        assessid = row["assessid"]

        final_year = final_assessment_year(row["assessyear"])

        if final_year is None:
            unreadable_years += 1

        if final_year is None and unreadable_years <= 20:
            problems.append(
                f"Unreadable assessyear for stockid {stockid}, "
                f"assessid {assessid}: {row['assessyear']!r}."
            )

        if missing(stockid) or missing(assessid):
            missing_ids += 1
            continue

        if stockid not in stocks:
            unknown_stocks += 1
            continue

        if assessid in assessments[stockid]:
            duplicate_ids += 1
            continue

        assessments[stockid][assessid] = {
            "assessid": assessid,
            "assessmethod": row["assessmethod"],
            "final_year": final_year,
            "mostrecent_raw": raw,
        }

    if missing_ids:
        problems.append(
            f"Sheet assessment contains {missing_ids} rows "
            "with missing stockid or assessid."
        )

    if unknown_stocks:
        problems.append(
            f"Sheet assessment contains {unknown_stocks} rows "
            "whose stockid is absent from the stock sheet."
        )

    if duplicate_ids:
        problems.append(
            f"Sheet assessment contains {duplicate_ids} duplicate "
            "(stockid, assessid) rows; first occurrence used."
        )

    if unreadable_years:
        problems.append(
            f"Sheet assessment contains {unreadable_years} rows "
            "with unreadable assessyear (up to 20 examples "
            "listed above)."
        )

    raw_counts = [
        {
            "mostrecent_raw": mostrecent_values[key],
            "count": mostrecent_counts[key],
        }
        for key in sorted(
            mostrecent_counts,
            key=lambda item: (item[0], str(item[1])),
        )
    ]

    return assessments, raw_counts


def read_timeseries(workbook, stocks, assessments, problems):
    coverage = defaultdict(
        lambda: defaultdict(lambda: defaultdict(set))
    )
    family_stocks = defaultdict(set)

    names = [
        name
        for name in workbook.sheetnames
        if name.startswith("timeseries.")
    ]

    for expected in (
        "timeseries.1",
        "timeseries.2",
        "timeseries.3",
    ):
        if expected not in names:
            problems.append(
                f"Sheet {expected} was not found."
            )

    for name in names:
        invalid_years = 0
        missing_ids = 0
        missing_families = 0
        unknown_stocks = 0
        unknown_assessments = 0

        for row in selected_rows(
            workbook[name], TIMESERIES_COLUMNS, problems
        ):
            stockid = row["stockid"]
            assessid = row["assessid"]
            family = series_family(row["tsid"])
            year = integer_series_year(row["tsyear"])

            if year is None:
                invalid_years += 1

            if family is None:
                missing_families += 1

            if family is not None:
                family_stocks[family]

                if not missing(stockid):
                    family_stocks[family].add(stockid)

            if missing(stockid) or missing(assessid):
                missing_ids += 1
                continue

            if stockid not in stocks:
                unknown_stocks += 1
                continue

            if assessid not in assessments.get(stockid, {}):
                unknown_assessments += 1
                continue

            if family is None:
                continue

            # Presence is independent of valid year coverage.
            years = coverage[stockid][assessid][family]

            if year is not None:
                years.add(year)

        if invalid_years:
            problems.append(
                f"Sheet {name} contains {invalid_years} rows "
                "with missing or non-integer tsyear."
            )

        if missing_ids:
            problems.append(
                f"Sheet {name} contains {missing_ids} rows "
                "with missing stockid or assessid."
            )

        if missing_families:
            problems.append(
                f"Sheet {name} contains {missing_families} rows "
                "without a readable series family."
            )

        if unknown_stocks:
            problems.append(
                f"Sheet {name} contains {unknown_stocks} rows "
                "whose stockid is absent from the stock sheet."
            )

        if unknown_assessments:
            problems.append(
                f"Sheet {name} contains {unknown_assessments} "
                "rows without a matching assessment."
            )

    return coverage, family_stocks


def method_statistics(assessments):
    distinct_methods = {
        assessment["assessmethod"]
        for assessment in assessments
        if not missing(assessment["assessmethod"])
    }

    eligible = [
        assessment
        for assessment in assessments
        if not missing(assessment["assessmethod"])
        and assessment["final_year"] is not None
    ]

    eligible.sort(
        key=lambda assessment: (
            assessment["final_year"],
            str(assessment["assessid"]),
        )
    )

    changes = sum(
        previous["assessmethod"] != current["assessmethod"]
        for previous, current in zip(eligible, eligible[1:])
    )

    return {
        "distinct_assessmethod_count": len(distinct_methods),
        "method_change_count": changes,
        "method_change_excluded": (
            len(assessments) - len(eligible)
        ),
    }


def stock_coverage(stock, assessments, coverage):
    assessment_list = list(assessments.values())

    entry = dict(stock)
    entry["assessment_count"] = len(assessment_list)
    entry.update(method_statistics(assessment_list))

    entry["mostrecent_labels"] = [
        {
            "assessid": assessment["assessid"],
            "mostrecent_raw": assessment["mostrecent_raw"],
        }
        for assessment in sorted(
            assessment_list,
            key=lambda item: str(item["assessid"]),
        )
    ]

    group_assessments = {
        group: {}
        for group in READING_GROUPS
    }

    group_years = {
        group: set()
        for group in READING_GROUPS
    }

    for assessid in assessments:
        families = coverage.get(assessid, {})

        for group, group_families in READING_GROUPS.items():
            present = [
                family
                for family in group_families
                if family in families
            ]

            if not present:
                continue

            years = set()

            for family in present:
                years.update(families[family])

            group_assessments[group][assessid] = years
            group_years[group].update(years)

    entry["reading_groups"] = {
        group: {
            "assessment_count": len(group_assessments[group]),
            "first_year": min(group_years[group], default=None),
            "last_year": max(group_years[group], default=None),
        }
        for group in READING_GROUPS
    }

    status_assessments = group_assessments["status"]

    overlap_pairs = 0
    largest_overlap = 0

    if len(status_assessments) >= 2:
        for first, second in combinations(
            status_assessments.values(), 2
        ):
            overlap = len(first & second)

            if overlap > 0:
                overlap_pairs += 1

            largest_overlap = max(largest_overlap, overlap)

    entry["status_overlap"] = {
        "overlapping_assessment_pairs": overlap_pairs,
        "largest_overlapping_year_count": largest_overlap,
    }

    entry["joint_coverage"] = {
        "survey_cpue_years": len(
            group_years["survey"] & group_years["cpue"]
        ),
        "limit_paired_catch_years": len(
            group_years["limit"] & group_years["paired_catch"]
        ),
        "limit_advised_years": len(
            group_years["limit"] & group_years["advised"]
        ),
    }

    return entry


def summarize(stocks, family_stocks, mostrecent_counts):
    assessment_counts = [
        stock["assessment_count"]
        for stock in stocks
    ]

    return {
        "stocks_total": len(stocks),
        "assessment_count_distribution": {
            "0": sum(
                count == 0 for count in assessment_counts
            ),
            "1": sum(
                count == 1 for count in assessment_counts
            ),
            "2": sum(
                count == 2 for count in assessment_counts
            ),
            "3-5": sum(
                3 <= count <= 5 for count in assessment_counts
            ),
            "6_or_more": sum(
                count >= 6 for count in assessment_counts
            ),
        },
        "status_overlap_stock_counts": {
            str(threshold): sum(
                stock["status_overlap"][
                    "largest_overlapping_year_count"
                ] >= threshold
                for stock in stocks
            )
            for threshold in (5, 10, 20)
        },
        "reading_group_stock_counts": {
            group: sum(
                stock["reading_groups"][group][
                    "assessment_count"
                ] > 0
                for stock in stocks
            )
            for group in READING_GROUPS
        },
        "joint_coverage_at_least_10_years": {
            key: sum(
                stock["joint_coverage"][key] >= 10
                for stock in stocks
            )
            for key in (
                "survey_cpue_years",
                "limit_paired_catch_years",
                "limit_advised_years",
            )
        },
        "series_family_count": len(family_stocks),
        "series_family_stock_counts": [
            {
                "family": family,
                "stock_count": len(family_stocks[family]),
            }
            for family in sorted(family_stocks)
        ],
        "mostrecent_counts": mostrecent_counts,
    }


def inspect_workbook(workbook, result):
    problems = result["problems"]

    stocks = read_stocks(workbook, problems)

    assessments, mostrecent_counts = read_assessments(
        workbook, stocks, problems
    )

    coverage, family_stocks = read_timeseries(
        workbook, stocks, assessments, problems
    )

    for stockid in sorted(stocks, key=str):
        result["stocks"].append(
            stock_coverage(
                stocks[stockid],
                assessments.get(stockid, {}),
                coverage.get(stockid, {}),
            )
        )

    result["summary"] = summarize(
        result["stocks"],
        family_stocks,
        mostrecent_counts,
    )


def inspect_archive(archive_path, temp_dir, result):
    with zipfile.ZipFile(archive_path) as archive:
        matches = [
            member
            for member in archive.infolist()
            if not member.is_dir()
            and member.filename.endswith(WORKBOOK_SUFFIX)
        ]

        if not matches:
            result["problems"].append(
                f"No workbook ending with {WORKBOOK_SUFFIX!r} "
                "was found in the archive."
            )
            return False

        if len(matches) != 1:
            result["problems"].append(
                f"Found {len(matches)} workbooks ending with "
                f"{WORKBOOK_SUFFIX!r}; no unique match."
            )
            return False

        member = matches[0]
        result["source"]["workbook_path"] = member.filename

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
            inspect_workbook(workbook, result)
        finally:
            workbook.close()

    return True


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
            "workbook_path": None,
        },
        "summary": {},
        "stocks": [],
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

            if not inspect_archive(
                archive_path, temp_dir, result
            ):
                return 1

        return 0

    except Exception as exc:
        result["problems"].append(
            f"Coverage check failed: {type(exc).__name__}: {exc}"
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
