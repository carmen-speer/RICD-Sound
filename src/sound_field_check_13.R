# Field check 13: newer Stock SMART biomass series for the US (North Pacific council) simulation stocks
# (metadata only). Written by Claude, December 18, 2026, under that day's power ruling (option A:
# extend outcome observation for US stocks only, through Stock SMART; newest assessment's whole series).
# For each of the 15 US-NPFMC stocks in data/simulation/sim_inputs.csv with a ruled Stock SMART match
# (data/field_check/biomass_refpoint_check.json), lists every dated assessment's year, and for each
# assessment's abundance series: the description and unit labels (numbers masked as # unless a percent)
# and the first and last year with a filled abundance cell (is.na only). Reports the newest assessment's
# last abundance year beside the stock's registered RAM biomass type and observation end (ascertain_to).
# No value, outcome, closure or score is read into any output, printed or committed.
# Output: data/field_check/stocksmart_extension_check.json
suppressMessages({library(stocksmart); library(jsonlite)})
d <- stocksmart::stockAssessmentData
norm <- function(x) tolower(gsub("[^A-Za-z0-9]", "", x))
nm <- setNames(names(d), norm(names(d)))
col <- function(k) { if (!k %in% names(nm)) stop(paste("column not found:", k)); nm[[k]] }
c_name <- col("stockname"); c_ay <- col("assessmentyear"); c_y <- col("year"); c_val <- col("value")
c_met <- col("metric"); c_desc <- col("description"); c_unit <- col("units")
mask <- function(x) { x <- as.character(x); x[is.na(x)] <- ""; gsub("(?<![0-9.])[0-9]+(?:\\.[0-9]+)?(?![0-9.]|\\s*%)", "#", x, perl = TRUE) }
sim <- read.csv("data/simulation/sim_inputs.csv", stringsAsFactors = FALSE)
sim <- sim[sim$institution == "US-NPFMC", ]
if (nrow(sim) != 15) stop(paste("expected 15 US-NPFMC stocks, found", nrow(sim)))
m <- fromJSON("data/field_check/biomass_refpoint_check.json")$stocksmart_matches
m <- m[!is.na(m$stocksmart_name) & trimws(m$stocksmart_name) != "", c("stockid", "stocksmart_name")]
out <- list(run_utc = format(Sys.time(), tz = "UTC", usetz = TRUE),
            stocksmart_version = as.character(packageVersion("stocksmart")),
            rules = "metadata only: labels with numbers masked, years with filled abundance cells; no values",
            stocks = list())
for (i in seq_len(nrow(sim))) {
  sid <- sim$stockid[i]
  rec <- list(stockid = sid, ram_biomass_series = sim$biomass_series[i], ram_ascertain_to = sim$ascertain_to[i])
  sm <- m$stocksmart_name[m$stockid == sid]
  if (length(sm) != 1) { rec$stocksmart_name <- NA; rec$note <- "no ruled Stock SMART match"; out$stocks[[sid]] <- rec; next }
  rec$stocksmart_name <- sm
  a <- d[d[[c_name]] == sm & norm(d[[c_met]]) == "abundance", ]
  ays <- sort(unique(a[[c_ay]]))
  rec$assessments <- lapply(ays, function(ay) {
    b <- a[a[[c_ay]] == ay, ]
    yrs <- b[[c_y]][!is.na(b[[c_val]])]
    list(assessment_year = ay,
         descriptions = unique(mask(b[[c_desc]])), units = unique(mask(b[[c_unit]])),
         first_filled_year = if (length(yrs)) min(yrs) else NA, last_filled_year = if (length(yrs)) max(yrs) else NA)
  })
  if (length(ays)) {
    newest <- rec$assessments[[length(ays)]]
    rec$newest_assessment_year <- newest$assessment_year
    rec$newest_last_filled_year <- newest$last_filled_year
    rec$years_gained_over_ram <- max(0, newest$last_filled_year - sim$ascertain_to[i])
  }
  out$stocks[[sid]] <- rec
}
dir.create("data/field_check", recursive = TRUE, showWarnings = FALSE)
writeLines(toJSON(out, auto_unbox = TRUE, pretty = TRUE, na = "null"), "data/field_check/stocksmart_extension_check.json")
cat(sprintf("stocks %d, matched %d\n", length(out$stocks), sum(!sapply(out$stocks, function(s) is.na(s$stocksmart_name)))))
