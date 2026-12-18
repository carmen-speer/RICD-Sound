# Field check 8: Stock SMART candidates for the cohort's US and Atlantic stocks (metadata only).
# Written by Claude, December 17, 2026, for the moving-baseline instrument (Gate E item 10).
# Lists, for each cohort stock that could have a Stock SMART record, every Stock SMART stock whose
# name contains the species and area terms, and counts that stock's dated assessments and the
# assessments on which each reference point is filled (is.na only). Matching is then ruled from
# names under protocol draft 9, section 14, rule 2 (species and area agree; several candidates or
# partial overlap = ambiguous, excluded). No value is written, printed or committed.
# Output: data/field_check/stocksmart_cohort_candidates.json
suppressMessages({library(stocksmart); library(jsonlite)})
s <- stocksmart::stockAssessmentSummary
norm <- function(x) tolower(gsub("[^A-Za-z0-9]", "", x))
nm <- setNames(names(s), norm(names(s)))
col <- function(k) { if (!k %in% names(nm)) stop(paste("column not found:", k)); nm[[k]] }
name_col <- col("stockname"); year_col <- col("assessmentyear"); mon_col <- col("assessmentmonth")
present <- function(v) !is.na(v) & trimws(as.character(v)) != ""
targets <- list(
  ALPLAICBSAI = c("plaice", "bering|aleutian"), ARFLOUNDBSAI = c("arrowtooth|kamchatka", "bering|aleutian"),
  ARFLOUNDGA = c("arrowtooth", "gulf of alaska"), ATKABSAI = c("atka", "bering|aleutian"),
  FLSOLEGA = c("flathead", "gulf of alaska"), GHALBSAI = c("greenland", "bering|aleutian"),
  NROCKBSAI = c("northern rockfish", "bering|aleutian"), PCODGA = c("pacific cod", "gulf of alaska"),
  PERCHEBSAI = c("ocean perch", "bering|aleutian"), POPERCHGA = c("ocean perch", "gulf of alaska"),
  REXSOLEGA = c("rex sole", "gulf of alaska"), WPOLLAI = c("pollock", "aleutian"),
  WPOLLEBS = c("pollock", "bering"), WPOLLGA = c("pollock", "gulf of alaska"),
  YSOLEBSAI = c("yellowfin sole", "bering|aleutian"), YELLGB = c("yellowtail", "georges"),
  ALBANATL = c("albacore", "north atlantic"), ALBASATL = c("albacore", "south atlantic"),
  SWORDNATL = c("swordfish", "north atlantic"), SWORDSATL = c("swordfish", "south atlantic"))
fields <- c(blimit = "blimit", bmsy = "bmsy", estimated_b = "estimatedb")
names_l <- tolower(s[[name_col]])
out <- list(run_utc = format(Sys.time(), tz = "UTC", usetz = TRUE),
            stocksmart_version = as.character(packageVersion("stocksmart")), stocks = list())
for (id in names(targets)) {
  t <- targets[[id]]
  hit <- grepl(t[1], names_l) & grepl(t[2], names_l)
  cands <- sort(unique(s[[name_col]][hit]))
  out$stocks[[id]] <- lapply(cands, function(cn) {
    r <- s[[name_col]] == cn
    key <- paste(s[[year_col]][r], s[[mon_col]][r])
    res <- list(stocksmart_name = cn, dated_assessments = length(unique(key)),
                first_assessment_year = min(s[[year_col]][r]), last_assessment_year = max(s[[year_col]][r]))
    for (f in names(fields)) res[[paste0(f, "_assessments")]] <- length(unique(key[present(s[[col(fields[[f]])]][r])]))
    res
  })
}
dir.create("data/field_check", recursive = TRUE, showWarnings = FALSE)
writeLines(toJSON(out, auto_unbox = TRUE, pretty = TRUE), "data/field_check/stocksmart_cohort_candidates.json")
cat(sprintf("targets %d, with candidates %d\n", length(targets), sum(lengths(out$stocks) > 0)))
