options(digits = 17, mc.cores = 1)
suppressPackageStartupMessages(library(lavaan))
args <- commandArgs(TRUE)
stopifnot(length(args) == 2L)
raw <- read.csv(args[1], na.strings = c("", "NA"))
root <- args[2]
out <- function(name) read.csv(file.path(root, paste0(name, ".csv")), check.names = FALSE)
equal <- function(a, b, tolerance = 1e-9) {
  stopifnot(isTRUE(all.equal(as.numeric(unlist(a)), as.numeric(unlist(b)),
                             tolerance = tolerance)))
}
spec <- out("cfa_specifications")
expected <- out("cfa_fit")
loading <- out("cfa_loadings")
residuals <- out("cfa_residual_correlations")
for (i in seq_len(nrow(spec))) {
  name <- spec$model[i]
  syntax <- spec$syntax[i]
  items <- unique(regmatches(syntax, gregexpr("Q[0-9]+", syntax))[[1]])
  member <- toupper(raw$retained) == "TRUE"
  if (spec$population[i] == "Dissenters") member <- member & toupper(raw$dissenter) == "TRUE"
  response <- na.omit(raw[member, items])
  fit <- cfa(syntax, data = response, estimator = "WLSMV", ordered = colnames(response),
             std.lv = TRUE)
  record <- expected[expected$model == name, ]
  equal(nobs(fit), record$n)
  stopifnot(lavInspect(fit, "converged") == record$converged)
  stopifnot(lavInspect(fit, "post.check") == record$admissible)
  measure <- c("chisq", "df", "pvalue", "cfi", "tli", "rmsea", "srmr",
               "chisq.scaled", "df.scaled", "pvalue.scaled", "cfi.scaled", "tli.scaled",
               "rmsea.scaled", "rmsea.ci.lower.scaled", "rmsea.ci.upper.scaled",
               "cfi.robust", "tli.robust", "rmsea.robust", "rmsea.ci.lower.robust",
               "rmsea.ci.upper.robust")
  equal(fitMeasures(fit)[measure], record[measure])
  params <- parameterEstimates(fit)
  params <- params[params$op == "=~", ]
  standardized <- standardizedSolution(fit)
  standardized <- standardized[standardized$op == "=~", ]
  rows <- loading[loading$model == name, ]
  stopifnot(identical(rows$factor, params$lhs), identical(rows$item, params$rhs))
  equal(params$est, rows$estimate)
  equal(params$se, rows$se)
  equal(standardized$est.std, rows$standardized)
  check_residual <- cov2cor(lavInspect(fit, "sampstat")$cov) - cov2cor(fitted(fit)$cov)
  residual_rows <- residuals[residuals$model == name, ]
  matrix_indices <- cbind(match(residual_rows$item1, rownames(check_residual)),
                          match(residual_rows$item2, colnames(check_residual)))
  equal(check_residual[matrix_indices], residual_rows$residual)
}
ordinal <- out("reliability")
items <- out("inter_item_correlations")
for (key in unique(items$construct)) {
  pairs <- items[items$construct == key, ]
  r <- out(paste0("polychoric_", key))
  mat <- as.matrix(r[, -1])
  rownames(mat) <- r$item
  p <- ncol(mat)
  index <- cbind(match(pairs$item1, r$item), match(pairs$item2, r$item))
  equal(pairs$polychoric, mat[index])
  alpha <- p / (p - 1) * (1 - p / sum(mat))
  equal(alpha, ordinal$estimate[ordinal$construct == key &
                                  ordinal$estimate_type == "Ordinal alpha"])
  kmo <- function(r) {
    p <- cov2cor(solve(r))
    use <- upper.tri(r)
    sum(r[use]^2) / (sum(r[use]^2) + sum(p[use]^2))
  }
  efa <- out("efa_summary")
  equal(kmo(mat), efa$KMO[efa$construct == key])
  roots <- out("efa_roots_and_map")
  equal(eigen(mat, symmetric = TRUE, only.values = TRUE)$values,
        roots$full_eigenvalue[roots$construct == key])
}
cat("Independently refitted 10 WLSMV models and verified polychoric item coefficients,",
    "ordinal alpha, KMO and full eigenvalues for all six sections.\n")
