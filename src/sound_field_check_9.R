# Field check 9, part A: floor-definition labels for the 18 Stock SMART cohort matches (metadata only).
# Written by Claude, December 17, 2026, under the Alaska floor ruling (option A): for each dated
# assessment, whether BMSY, the biomass limit and estimated biomass are filled (is.na only), and the
# text of every basis, unit and level label column, so each stock's tier (Tiers 1-2 direct BMSY,
# Tier 3 B35% proxy, Tiers 4-6 overfished undefined) and biomass type (spawning or total) can be read.
# Any number in a label is masked as # unless it is a percentage (such as B35%), so no value can be
# written, printed or committed. Measurement cells are never read.
# Output: data/field_check/stocksmart_floor_labels.json
suppressMessages({library(stocksmart); library(jsonlite)})
s <- stocksmart::stockAssessmentSummary
norm <- function(x) tolower(gsub("[^A-Za-z0-9]", "", x))
nm <- setNames(names(s), norm(names(s)))
col <- function(k) { if (!k %in% names(nm)) stop(paste("column not found:", k)); nm[[k]] }
name_col <- col("stockname"); year_col <- col("assessmentyear"); mon_col <- col("assessmentmonth")
present <- function(v) !is.na(v) & trimws(as.character(v)) != ""
mask <- function(x) { x <- as.character(x); x[is.na(x)] <- ""; gsub("(?<![0-9.])[0-9]+(?:\\.[0-9]+)?(?![0-9.]|\\s*%)", "#", x, perl = TRUE) }
label_cols <- names(s)[grepl("(basis|unit|level|tier)$", norm(names(s)))]
if (length(label_cols) == 0) stop("no basis, unit, level or tier label columns found")
matches <- fromJSON("data/field_check/biomass_refpoint_check.json")$stocksmart_matches$stocksmart_name
matches <- matches[!is.na(matches) & trimws(matches) != ""]  # the two "no Stock SMART record" entries
if (length(matches) != 18) stop(paste("expected 18 ruled matches, found", length(matches)))
missing <- setdiff(matches, unique(s[[name_col]]))
if (length(missing) > 0) stop(paste("ruled match not in Stock SMART:", paste(missing, collapse = "; ")))
out <- list(run_utc = format(Sys.time(), tz = "UTC", usetz = TRUE),
            stocksmart_version = as.character(packageVersion("stocksmart")),
            label_columns = label_cols, all_column_names = names(s), stocks = list())
for (cn in matches) {
  r <- which(s[[name_col]] == cn)
  r <- r[order(s[[year_col]][r], s[[mon_col]][r])]
  out$stocks[[cn]] <- lapply(r, function(i) {
    a <- list(assessment_year = s[[year_col]][i], assessment_month = as.character(s[[mon_col]][i]),
              bmsy_filled = present(s[[col("bmsy")]][i]), blimit_filled = present(s[[col("blimit")]][i]),
              estimated_b_filled = present(s[[col("estimatedb")]][i]))
    for (lc in label_cols) a[[lc]] <- mask(s[[lc]][i])
    a
  })
}
dir.create("data/field_check", recursive = TRUE, showWarnings = FALSE)
writeLines(toJSON(out, auto_unbox = TRUE, pretty = TRUE), "data/field_check/stocksmart_floor_labels.json")
cat(sprintf("stocks %d, assessments %d, label columns %d\n", length(out$stocks), sum(lengths(out$stocks)), length(label_cols)))
