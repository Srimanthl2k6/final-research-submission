options(digits = 17)
args <- commandArgs(TRUE)
stopifnot(length(args) == 2L)
raw <- read.csv(args[1], na.strings = c("", "NA"))
root <- args[2]
read <- function(name) read.csv(file.path(root, paste0(name, ".csv")))
raw <- raw[toupper(raw$retained) == "TRUE", ]
map <- read("model_covariate_coding")
dictionary <- function(field, values) {
  entries <- map[map$field == field, ]
  entries$model[match(values, entries$source)]
}
raw$gender <- dictionary("gender", raw$gender_raw)
raw$level <- dictionary("study level", raw$level_raw)
raw$discipline <- dictionary("discipline", raw$discipline_raw)
stricter <- !apply(raw[, c("exact", "near", "run10", "periodic")], 1, function(x)
  any(toupper(x) == "TRUE"))
cases <- list(primary = raw, additional_quality = raw[stricter, ])
results <- read("hypothesis_robustness")
known <- c(H13 = 13L, H14 = 14L, E1 = 15L, E2 = 16L)
adjust <- function(x) {
  frequencies <- table(x$discipline)
  sparse <- names(frequencies)[frequencies < 5]
  if (length(sparse) && sum(frequencies[sparse]) < 5) {
    remaining <- sort(frequencies[!names(frequencies) %in% sparse])
    sparse <- c(sparse, names(remaining)[1])
  }
  x$discipline[x$discipline %in% sparse] <- "Pooled disciplines"
  x
}

for (scenario in names(cases)) {
  for (identifier in names(known)) {
    row <- results[results$scenario == scenario & results$hypothesis == identifier &
                     results$score == "FS_mean", ]
    strain <- startsWith(identifier, "H")
    frame <- cases[[scenario]]
    if (strain) frame <- frame[toupper(frame$dissenter) == "TRUE", ]
    frame <- adjust(frame)
    controls <- model.matrix(~ age + gender + level + discipline, frame)
    scores <- cbind(x = frame$ODE, m = frame[[if (strain) "DRES" else "CE"]],
                    y = frame[[row$outcome]])
    stopifnot(row$n == nrow(scores))
    seed <- if (scenario == "primary") 31000L else 31600L
    set.seed(seed + known[[identifier]])
    draw <- replicate(5000L, {
      ix <- sample.int(nrow(scores), replace = TRUE)
      residual <- qr.resid(qr(controls[ix, , drop = FALSE]), scores[ix, , drop = FALSE])
      a <- sum(residual[, "x"] * residual[, "m"]) / sum(residual[, "x"]^2)
      a * qr.coef(qr(residual[, c("x", "m")]), residual[, "y"])[2]
    })
    got <- c(sd(draw), unname(quantile(draw, probs = c(.025, .975))))
    expected <- c(row$se, row$low, row$high)
    stopifnot(isTRUE(all.equal(got, expected, tolerance = 1e-10)))
  }
}
cat("Verified 5,000-draw indirect SEs and percentile intervals for all four paths",
    "in both distinct quality-screen populations.\n")
