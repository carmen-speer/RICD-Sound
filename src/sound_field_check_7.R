# Field check 7: reference-point presence per assessment in NOAA Stock SMART (metadata only).
# Written by Claude, December 17, 2026, for the moving-baseline instrument (Gate E item 10).
# Revision 2 (same evening): stocksmart installed from its GitHub repository (it is not on CRAN; the first run failed at library()).
# Reads the stocksmart package's assessment summary table and records, for each reference-point
# field, whether a cell is filled (is.na only). No value is written, printed or committed: outputs
# are counts of rows, stocks and assessments with each field present, and how many stocks have two
# or more dated assessments carrying the same reference point (so a revision can be read).
# Output: data/field_check/stocksmart_refpoint_presence.json
suppressMessages({library(stocksmart); library(jsonlite)})
s <- stocksmart::stockAssessmentSummary
norm <- function(x) tolower(gsub("[^A-Za-z0-9]", "", x))
nm <- setNames(names(s), norm(names(s)))
pick <- function(...) { for (k in c(...)) if (k %in% names(nm)) return(nm[[k]]); NA_character_ }
id_col   <- pick("stockid", "stock_id", "entityname", "stockname")
year_col <- pick("assessmentyear")
mon_col  <- pick("assessmentmonth")
if (is.na(id_col) || is.na(year_col)) stop("expected stock and assessment-year columns not found")
fields <- c(blimit = "blimit", bmsy = "bmsy", flimit = "flimit", fmsy = "fmsy", ftarget = "ftarget",
            msy = "msy", b_over_blimit = "bblimit", b_over_bmsy = "bbmsy", estimated_b = "estimatedb")
present <- function(v) !is.na(v) & trimws(as.character(v)) != ""
out <- list(run_utc = format(Sys.time(), tz = "UTC", usetz = TRUE),
            stocksmart_version = as.character(packageVersion("stocksmart")),
            r_version = R.version.string, columns = names(s),
            rows = nrow(s), stocks = length(unique(s[[id_col]])),
            dating = list(assessment_year_present = sum(present(s[[year_col]])),
                          assessment_month_present = if (is.na(mon_col)) NA else sum(present(s[[mon_col]]))),
            fields = list())
key <- paste(s[[year_col]], if (is.na(mon_col)) "" else s[[mon_col]])
for (f in names(fields)) {
  col <- nm[[fields[[f]]]]
  if (is.null(col)) { out$fields[[f]] <- list(column_found = FALSE); next }
  p <- present(s[[col]])
  per_stock <- tapply(key[p], s[[id_col]][p], function(k) length(unique(k)))
  out$fields[[f]] <- list(column = col, column_found = TRUE, rows_present = sum(p),
    stocks_any = length(per_stock),
    stocks_two_or_more_dated_assessments = sum(per_stock >= 2),
    stocks_three_or_more_dated_assessments = sum(per_stock >= 3))
}
dir.create("data/field_check", recursive = TRUE, showWarnings = FALSE)
writeLines(toJSON(out, auto_unbox = TRUE, pretty = TRUE, na = "null"), "data/field_check/stocksmart_refpoint_presence.json")
cat(sprintf("rows %d, stocks %d, fields %d\n", out$rows, out$stocks, length(out$fields)))
