options(digits = 17, warn = 1, mc.cores = 1L)
suppressPackageStartupMessages({
  library(psych)
  library(lavaan)
  library(semTools)
})
args <- commandArgs(TRUE)
stopifnot(length(args) == 3L)
d <- read.csv(args[1], na.strings = c("", "NA"))
d <- subset(d, toupper(retained) == "TRUE")
dissent <- toupper(d$dissenter) == "TRUE"
out <- args[2]
mode <- match.arg(args[3], c("efa", "cfa"))
write_table <- function(x, name) {
  x[] <- lapply(x, function(value) {
    if (is.double(value)) replace(sprintf("%.17g", value), is.na(value), NA_character_)
    else value
  })
  write.csv(x, file.path(out, paste0(name, ".csv")), row.names = FALSE, na = "")
}
bind <- function(x) do.call(rbind, x)
sections <- list(ODE = 1:13, CE = 14:23, CCP = 24:35, DRES = 36:45,
                 PWB = 46:55, FS = 56:63)
names_warn <- c("phase", "model", "message", "count")

capture <- function(expression) {
  warnings <- character()
  value <- tryCatch(withCallingHandlers(expression, warning = function(w) {
    warnings <<- c(warnings, conditionMessage(w))
    invokeRestart("muffleWarning")
  }), error = function(e) {
    warnings <<- c(warnings, paste("ERROR", conditionMessage(e)))
    NULL
  })
  list(value = value, warnings = warnings)
}
warning_table <- function(warnings, phase, model) {
  counts <- table(warnings)
  data.frame(phase = rep(phase, length(counts)), model = rep(model, length(counts)),
             message = names(counts) %||% character(0), count = as.integer(counts))
}
`%||%` <- function(x, y) if (is.null(x)) y else x
positive <- function(r) {
  if (min(eigen(r, symmetric = TRUE, only.values = TRUE)$values) <= 1e-7) {
    suppressWarnings(psych::cor.smooth(r))
  } else r
}
poly_reference <- function(x) {
  x <- as.matrix(x)
  if (any(apply(x, 2, function(v) length(unique(v))) < 2)) stop("Invariant ordinal indicator")
  # Keep global thresholds and the same continuity correction for each resample.
  result <- suppressMessages(psych::polychoric(x, smooth = FALSE, global = TRUE,
                                                correct = .5, progress = FALSE)$rho)
  dimnames(result) <- list(colnames(x), colnames(x))
  result
}
poly <- function(x) {
  x <- as.matrix(x)
  k <- ncol(x)
  width <- max(x)
  margins <- vapply(seq_len(k), function(i) tabulate(x[, i], nbins = width),
                    integer(width))
  if (any(colSums(margins > 0) < 2)) stop("Invariant ordinal indicator")
  global <- all(margins > 0)
  threshold <- function(p) qnorm(pmin(1, pmax(0, cumsum(p)[-length(p)])))
  taus <- apply(margins / nrow(x), 2, threshold)
  estimate_pair <- function(i, j) {
    counts <- matrix(tabulate(x[, i] + width * (x[, j] - 1), nbins = width^2), width)
    probabilities <- counts / sum(counts)
    if (global) {
      r <- taus[, i]
      c <- taus[, j]
    } else {
      probabilities <- probabilities[rowSums(counts) > 0, colSums(counts) > 0, drop = FALSE]
      probabilities[probabilities == 0] <- .5 / sum(counts)
      r <- threshold(rowSums(probabilities))
      c <- threshold(colSums(probabilities))
    }
    pr <- pnorm(r)
    pc <- pnorm(c)
    r_grid <- rep(r, length(c))
    c_grid <- rep(c, each = length(r))
    finite <- is.finite(r_grid) & is.finite(c_grid)
    edge <- pmin(pnorm(r_grid), pnorm(c_grid))
    objective <- function(rho) {
      edge[finite] <- pbivnorm::pbivnorm(r_grid[finite], c_grid[finite], rho)
      cumulative <- rbind(cbind(matrix(edge, length(r), length(c)), pr), c(pc, 1))
      probability <- diff(cbind(0, diff(rbind(0, cumulative))) |> t()) |> t()
      include <- probabilities > 0 & probability > 0
      -sum(probabilities[include] * log(probability[include]))
    }
    optimize(objective, c(-1, 1))$minimum
  }
  pairs <- combn(k, 2)
  r <- matrix(0, k, k, dimnames = list(colnames(x), colnames(x)))
  r[t(pairs)] <- vapply(seq_len(ncol(pairs)), function(index)
    estimate_pair(pairs[1, index], pairs[2, index]), numeric(1))
  diag(r) <- .5
  r + t(r)
}
alpha <- function(r) {
  k <- ncol(r)
  k / (k - 1) * (1 - sum(diag(r)) / sum(r))
}
one_factor <- function(r) {
  first <- eigen(r, symmetric = TRUE)
  initial <- first$vectors[, 1] * sqrt(max(first$values[1] - 1, .05))
  indices <- upper.tri(r)
  objective <- function(x) sum((r[indices] - tcrossprod(x)[indices])^2)
  gradient <- function(x) {
    residual <- tcrossprod(x) - r
    diag(residual) <- 0
    2 * drop(residual %*% x)
  }
  fit <- optim(initial, objective, gradient, method = "L-BFGS-B",
               lower = -.999, upper = .999, control = list(factr = 1e6))
  if (fit$convergence != 0L) stop("MINRES one-factor optimization did not converge")
  fit$par * ifelse(sum(fit$par) < 0, -1, 1)
}
omega <- function(r) {
  loading <- one_factor(cov2cor(r))
  loading <- loading * sqrt(diag(r))
  sum(loading)^2 / (sum(loading)^2 + sum(diag(r) - loading^2))
}
common_values <- function(r) {
  diag(r) <- pmax(0, 1 - 1 / diag(solve(positive(r))))
  eigen(r, symmetric = TRUE, only.values = TRUE)$values
}
map_curve <- function(r) {
  ev <- eigen(r, symmetric = TRUE)
  vapply(0:(ncol(r) - 1), function(k) {
    residual <- if (k == 0) r else {
      selected <- seq_len(k)
      r - tcrossprod(sweep(ev$vectors[, selected, drop = FALSE], 2,
                          sqrt(pmax(ev$values[selected], 0)), "*"))
    }
    standardized <- cov2cor(residual)
    mean(standardized[upper.tri(standardized)]^2)
  }, numeric(1))
}
extraction <- function(r, k, n) {
  if (k == 1L) {
    load <- matrix(one_factor(r), ncol = 1,
                   dimnames = list(colnames(r), "MR1"))
    factor_cor <- matrix(1, 1, 1)
  } else {
    result <- psych::fa(r, nfactors = k, n.obs = n, fm = "minres", rotate = "oblimin",
                        scores = "none")
    load <- unclass(result$loadings)
    signs <- ifelse(colSums(load) < 0, -1, 1)
    load <- sweep(load, 2, signs, "*")
    factor_cor <- result$Phi * tcrossprod(signs)
  }
  list(load = load, phi = factor_cor)
}
permutations <- function(x) {
  if (length(x) == 1L) return(matrix(x, nrow = 1))
  bind(lapply(x, function(first) cbind(first, permutations(setdiff(x, first)))))
}
align <- function(loading, target) {
  k <- ncol(loading)
  similarity <- crossprod(
    sweep(loading, 2, sqrt(colSums(loading^2)), "/"),
    sweep(target, 2, sqrt(colSums(target^2)), "/"))
  orders <- permutations(seq_len(k))
  scores <- apply(orders, 1, function(order) sum(abs(similarity[cbind(order, seq_len(k))])))
  order <- orders[which.max(scores), ]
  signs <- ifelse(similarity[cbind(order, seq_len(k))] < 0, -1, 1)
  sweep(loading[, order, drop = FALSE], 2, signs, "*")
}
col_intervals <- function(draws) {
  t(apply(draws, 1, quantile, c(.025, .5, .975), na.rm = TRUE))
}

run_section <- function(name, index) {
  set.seed(42000L + index)
  items <- paste0("Q", sections[[name]])
  x <- as.matrix(d[if (name == "DRES") dissent else rep(TRUE, nrow(d)), items])
  x <- x[complete.cases(x), , drop = FALSE]
  n <- nrow(x)
  k <- ncol(x)
  logs <- list()
  raw <- cov(x)
  pearson <- cov2cor(raw)
  poly_fit <- capture(poly(x))
  logs[[1]] <- warning_table(poly_fit$warnings, "polychoric", name)
  stopifnot(!is.null(poly_fit$value))
  original <- poly_fit$value
  package_fit <- capture(poly_reference(x))
  logs[[length(logs) + 1L]] <- warning_table(package_fit$warnings, "psych comparison", name)
  package_error <- if (is.null(package_fit$value)) NA_real_ else
    max(abs(original - package_fit$value))
  if (is.finite(package_error) && package_error > 5e-4)
    stop("Vectorized polychoric reference comparison exceeded tolerance: ", package_error)
  r <- positive(original)
  minimum <- min(eigen(original, symmetric = TRUE, only.values = TRUE)$values)
  write_table(data.frame(item = items, original, check.names = FALSE), paste0("polychoric_", name))
  write_table(data.frame(item = items, pearson, check.names = FALSE), paste0("item_pearson_", name))
  ord <- c(alpha(r), omega(r))
  observed <- c(alpha(raw), omega(raw))
  splits <- combn(k, k %/% 2)
  split_values <- apply(splits, 2, function(cols) {
    # Flanagan/Rulon split-half formula uses the variance of the two half scores.
    a <- rowSums(x[, cols, drop = FALSE])
    b <- rowSums(x[, -cols, drop = FALSE])
    1 - var(a - b) / var(a + b)
  })
  obs_draws <- replicate(5000, {
    covariance <- cov(x[sample.int(n, replace = TRUE), , drop = FALSE])
    tryCatch(c(alpha(covariance), omega(covariance)),
             error = function(e) rep(NA_real_, 2))
  })
  ordinal_mats <- vector("list", 500)
  warning_log <- character()
  for (i in seq_along(ordinal_mats)) {
    attempt <- capture(positive(poly(x[sample.int(n, replace = TRUE), , drop = FALSE])))
    ordinal_mats[i] <- list(attempt$value)
    warning_log <- c(warning_log, attempt$warnings)
  }
  logs[[length(logs) + 1L]] <- warning_table(warning_log, "ordinal bootstrap", name)
  ord_draws <- vapply(ordinal_mats, function(mat) {
    if (is.null(mat)) return(rep(NA_real_, 2))
    tryCatch(c(alpha(mat), omega(mat)), error = function(e) rep(NA_real_, 2))
  }, numeric(2))
  bootstrap <- cbind(0, 0)[rep(1, 7), , drop = FALSE] * NA_real_
  bootstrap[1:4, ] <- rbind(col_intervals(obs_draws)[, c(1, 3)],
                           col_intervals(ord_draws)[, c(1, 3)])
  reliab <- data.frame(
    construct = name, n,
    estimate_type = c("Raw alpha", "Observed omega total", "Ordinal alpha",
                      "Ordinal omega total", "Split-half median", "Split-half minimum",
                      "Split-half maximum"),
    estimate = c(observed, ord, median(split_values), min(split_values), max(split_values)),
    lower = bootstrap[, 1], upper = bootstrap[, 2],
    successful = c(rowSums(is.finite(obs_draws)), rowSums(is.finite(ord_draws)), rep(NA, 3)),
    planned = c(5000, 5000, 500, 500, rep(NA, 3))
  )
  item_diagnostics <- bind(lapply(seq_len(k), function(i) {
    without <- raw[-i, -i]
    ordinal_without <- r[-i, -i]
    data.frame(construct = name, item = items[i],
               corrected_item_total = cor(x[, i], rowSums(x[, -i, drop = FALSE])),
               KMO_item = psych::KMO(r)$MSAi[i],
               alpha_deleted = alpha(without), observed_omega_deleted = omega(without),
               ordinal_alpha_deleted = alpha(ordinal_without),
               ordinal_omega_deleted = omega(ordinal_without))
  }))
  item_pairs <- combn(seq_len(k), 2)
  inter_item <- data.frame(construct = name, item1 = items[item_pairs[1, ]],
                           item2 = items[item_pairs[2, ]],
                           pearson = pearson[t(item_pairs)], polychoric = original[t(item_pairs)])
  inter_item$abs_poly_ge_80 <- abs(inter_item$polychoric) >= .8

  set.seed(52000L + index)
  null_roots <- function(draws, phase) {
    counts <- character()
    result <- replicate(draws, {
      permuted <- apply(x, 2, sample)
      attempt <- capture(common_values(positive(poly(permuted))))
      counts <<- c(counts, attempt$warnings)
      if (is.null(attempt$value)) rep(NA_real_, k) else attempt$value
    })
    logs[[length(logs) + 1L]] <<- warning_table(counts, phase, name)
    result
  }
  null <- null_roots(200, "parallel permutations")
  completed <- sum(is.finite(null[1, ]))
  thresholds <- apply(null, 1, quantile, probs = .95, na.rm = TRUE)
  roots <- common_values(r)
  parallel_n <- sum(cumprod(roots > thresholds))
  map <- map_curve(r)
  map_n <- which.min(map) - 1L
  repeat_ccp <- NULL
  if (name == "CCP") {
    null_ccp <- null_roots(400, "CCP repeat permutations")
    repeat_ccp <- data.frame(reference = c("Main", "Independent repeat"),
                             observed_second_root = roots[2],
                             threshold_95 = c(thresholds[2], quantile(null_ccp[2, ], .95,
                                                                     na.rm = TRUE)),
                             draws = c(completed, sum(is.finite(null_ccp[1, ]))))
    repeat_ccp$second_root_exceeds_threshold <-
      repeat_ccp$observed_second_root > repeat_ccp$threshold_95
  }
  counts <- unlist(lapply(seq_len(k), function(i) {
    table(factor(x[, i], levels = seq_len(if (name == "FS") 7 else 5)))
  }))
  bartlett <- psych::cortest.bartlett(r, n)
  candidate <- unique(c(1, pmax(1, min(parallel_n, k %/% 2)),
                        pmax(1, min(map_n, k %/% 2)), if (name == "DRES") 2))
  summary <- data.frame(construct = name, n, items = k, minimum_eigenvalue = minimum,
                        smoothed = minimum <= 1e-7, KMO = psych::KMO(r)$MSA,
                        Bartlett_chisq = bartlett$chisq, Bartlett_df = bartlett$df,
                        Bartlett_p = bartlett$p.value, MAP_factors = map_n,
                        parallel_factors = parallel_n,
                        search_solutions = paste(candidate, collapse = " / "),
                        sparse_marginal_cells = sum(counts < 5), completed_parallel = completed,
                        max_difference_with_psych = package_error)
  root_table <- data.frame(construct = name, root = seq_len(k),
                           full_eigenvalue = eigen(r, symmetric = TRUE, only.values = TRUE)$values,
                           common_eigenvalue = roots, permuted_common_95 = thresholds,
                           MAP_for_previous_root = map)
  efa <- lapply(candidate, function(factors) {
    attempt <- capture(extraction(r, factors, n))
    logs[[length(logs) + 1L]] <<- warning_table(attempt$warnings, "EFA extraction", name)
    fit <- attempt$value
    if (is.null(fit)) return(NULL)
    load <- fit$load
    implied <- load %*% fit$phi %*% t(load)
    rmsr <- sqrt(mean((r - implied)[upper.tri(r)]^2))
    squared <- colSums(load * (load %*% fit$phi))
    loads <- data.frame(construct = name, factors, item = items, communality = diag(implied),
                        uniqueness = 1 - diag(implied), primary_factor = max.col(abs(load)),
                        secondary_abs_loading = if (factors > 1) apply(abs(load), 1, function(v)
                          sort(v, decreasing = TRUE)[2]) else NA_real_)
    loads$cross_loading_ge_30 <- loads$secondary_abs_loading >= .30
    for (nr in 1:max(3, max(candidate))) {
      loads[[paste0("loading", nr)]] <- if (nr <= factors) load[, nr] else NA_real_
    }
    var <- data.frame(construct = name, factors, factor = seq_len(factors), RMSR = rmsr,
                      rotation = if (factors > 1) "oblimin" else "none",
                      SS = squared, variance_proportion = squared / k,
                      cumulative_proportion = cumsum(squared) / k)
    phis <- expand.grid(factor1 = seq_len(factors), factor2 = seq_len(factors))
    phis <- data.frame(construct = name, factors, phis, correlation = as.vector(fit$phi))
    boot_warn <- character()
    boot <- vapply(ordinal_mats[1:150], function(mat) {
      if (is.null(mat)) return(rep(NA_real_, k * factors))
      attempt <- capture({
        extracted <- extraction(mat, factors, n)
        h2 <- rowSums(extracted$load * (extracted$load %*% extracted$phi))
        if (any(h2 > 1 + 1e-8)) stop("Improper bootstrap solution with communality above one")
        as.vector(align(extracted$load, load))
      })
      boot_warn <<- c(boot_warn, attempt$warnings)
      if (is.null(attempt$value)) rep(NA_real_, k * factors) else attempt$value
    }, numeric(k * factors))
    logs[[length(logs) + 1L]] <<- warning_table(boot_warn, "loading bootstrap", name)
    ci <- col_intervals(boot)
    stability <- data.frame(construct = name, factors, item = rep(items, factors),
                            factor = rep(seq_len(factors), each = k), loading = as.vector(load),
                            lower = ci[, 1], median = ci[, 2], upper = ci[, 3],
                            attempts = ncol(boot), usable = rowSums(is.finite(boot)))
    list(loadings = loads, variance = var, factor_correlations = phis, loading_bootstrap = stability)
  })
  set.seed(62000L + index)
  sparse <- replicate(100, {
    half <- x[sample.int(n, n %/% 2), , drop = FALSE]
    sum(vapply(seq_len(k), function(i) sum(table(factor(half[, i],
                  levels = seq_len(if (name == "FS") 7 else 5))) < 5), integer(1)))
  })
  result <- list(reliability = reliab, reliability_items = item_diagnostics,
                 inter_item_correlations = inter_item, efa_summary = summary,
                 efa_roots_and_map = root_table, ccp_parallel_repeat = repeat_ccp,
                 split_sample_feasibility = data.frame(construct = name, n, p = k,
                   half_n = n %/% 2, splits = length(sparse), median_sparse_cells = median(sparse),
                   fraction_any_sparse = mean(sparse > 0)),
                 efa_warnings = bind(logs))
  for (component in c("loadings", "variance", "factor_correlations", "loading_bootstrap")) {
    result[[paste0("efa_", component)]] <- bind(lapply(efa, `[[`, component))
  }
  message("Completed ordinal measurement section ", name, " (", n, " records)")
  result
}

if (mode == "efa") {
  cores <- min(6L, parallel::detectCores(logical = FALSE))
  if (.Platform$OS.type == "windows" || is.na(cores)) cores <- 1L
  results <- parallel::mclapply(seq_along(sections), function(i)
    run_section(names(sections)[i], i), mc.cores = cores)
  if (any(vapply(results, inherits, logical(1), "try-error"))) stop(paste(results, collapse = "\n"))
  for (name in names(results[[1]])) write_table(bind(lapply(results, `[[`, name)), name)
  writeLines(capture.output(sessionInfo()), file.path(out, "efa_session.txt"))
}

if (mode == "cfa") {
  line <- function(label, indexes) paste(label, "=~", paste0("Q", indexes, collapse = " + "))
  dres2 <- paste(line("Exhaustion", 36:42), line("Tension", 43:45), sep = "\n")
  model <- c(CE1 = line("CE", 14:23), DRES1 = line("DRES", 36:45),
             PWB1 = line("PWB", 46:55), DRES2 = dres2,
             DRES1_all = line("DRES", 36:45), DRES2_all = dres2,
             FS1 = line("FS", 56:63), WB1 = line("Wellbeing", 46:63),
             WB2 = paste(line("PWB", 46:55), line("FS", 56:63), sep = "\n"),
             REF4 = paste(vapply(c("CE", "DRES", "PWB", "FS"),
                          function(key) line(key, sections[[key]]), character(1)), collapse = "\n"))
  sources <- ifelse(names(model) %in% c("DRES1", "DRES2", "REF4"), "Dissenters", "Primary")
  write_table(data.frame(model = names(model), syntax = unname(model), population = sources,
                         coding = "Complete ordinal indicators"), "cfa_specifications")
  details <- lapply(seq_along(model), function(i) {
    name <- names(model)[i]
    items <- unique(regmatches(model[i], gregexpr("Q[0-9]+", model[i]))[[1]])
    x <- d[if (sources[i] == "Dissenters") dissent else rep(TRUE, nrow(d)), items]
    x <- x[complete.cases(x), , drop = FALSE]
    warnings <- list()
    estimate <- capture(lavaan::cfa(model[i], data = x, ordered = items,
                                    estimator = "WLSMV", std.lv = TRUE))
    warnings[[1]] <- warning_table(estimate$warnings, "CFA estimation", name)
    fit <- estimate$value
    converged <- !is.null(fit) && lavInspect(fit, "converged")
    measures <- c("chisq", "df", "pvalue", "cfi", "tli", "rmsea", "srmr",
                  "chisq.scaled", "df.scaled", "pvalue.scaled", "cfi.scaled", "tli.scaled",
                  "rmsea.scaled", "rmsea.ci.lower.scaled", "rmsea.ci.upper.scaled",
                  "cfi.robust", "tli.robust", "rmsea.robust",
                  "rmsea.ci.lower.robust", "rmsea.ci.upper.robust")
    metrics <- setNames(rep(NA_real_, length(measures)), measures)
    admissible <- NA
    min_latent <- NA_real_
    negative_residuals <- NA_integer_
    loads <- correlations <- residuals <- convergent <- NULL
    if (converged) {
      fit_indices <- capture(fitMeasures(fit))
      warnings[[2]] <- warning_table(fit_indices$warnings, "CFA fit indices", name)
      metrics[] <- unname(fit_indices$value[measures])
      latent <- lavInspect(fit, "cor.lv")
      min_latent <- min(eigen(latent, symmetric = TRUE, only.values = TRUE)$values)
      theta <- lavInspect(fit, "theta")
      negative_residuals <- sum(diag(theta) < 0)
      check <- capture(lavInspect(fit, "post.check"))
      warnings[[3]] <- warning_table(check$warnings, "CFA admissibility", name)
      admissible <- isTRUE(check$value) && min_latent > 0 && negative_residuals == 0
      parameters <- parameterEstimates(fit, standardized = TRUE)
      parameters <- parameters[parameters$op == "=~", ]
      loads <- data.frame(model = name, factor = parameters$lhs, item = parameters$rhs,
                          estimate = parameters$est, se = parameters$se,
                          ci_lower = parameters$ci.lower, ci_upper = parameters$ci.upper,
                          standardized = parameters$std.all)
      pairs <- which(upper.tri(latent), arr.ind = TRUE)
      correlations <- data.frame(model = rep(name, nrow(pairs)),
                                 factor1 = rownames(latent)[pairs[, 1]],
                                 factor2 = colnames(latent)[pairs[, 2]],
                                 correlation = latent[pairs])
      residual_fit <- capture(lavResiduals(fit, type = "cor.bentler",
                                            zstat = FALSE, summary = FALSE))
      warnings[[length(warnings) + 1L]] <- warning_table(residual_fit$warnings,
                                                         "CFA residual correlations", name)
      r <- residual_fit$value$cov
      upper <- which(upper.tri(r), arr.ind = TRUE)
      residuals <- data.frame(model = name, item1 = rownames(r)[upper[, 1]],
                              item2 = colnames(r)[upper[, 2]], residual = r[upper],
                              absolute_ge_10 = abs(r[upper]) >= .10)
      ave <- capture(semTools::AVE(fit))
      observed <- capture(semTools::compRelSEM(fit, ord.scale = TRUE))
      underlying <- capture(semTools::compRelSEM(fit, ord.scale = FALSE))
      warnings[[4]] <- warning_table(c(ave$warnings, observed$warnings, underlying$warnings),
                                      "CFA composite reliability and AVE", name)
      factors <- unique(loads$factor)
      get_est <- function(x) if (is.null(x)) rep(NA_real_, length(factors)) else unname(x[factors])
      convergent <- data.frame(model = name, factor = factors, AVE = get_est(ave$value),
                               observed_ordinal_reliability = get_est(observed$value),
                               latent_response_reliability = get_est(underlying$value))
    }
    headline <- data.frame(model = name, estimator = "WLSMV", n = nrow(x), converged,
                           admissible, negative_residuals, latent_min_eigen = min_latent,
                           max_abs_residual = if (is.null(residuals)) NA_real_ else
                             max(abs(residuals$residual)), as.list(metrics), check.names = FALSE)
    list(fit = fit, cfa_fit = headline, cfa_loadings = loads,
         cfa_factor_correlations = correlations, cfa_residual_correlations = residuals,
         cfa_ave_reliability = convergent, cfa_warnings = bind(warnings))
  })
  names(details) <- names(model)
  for (name in setdiff(names(details[[1]]), "fit"))
    write_table(bind(lapply(details, `[[`, name)), name)
  comparisons <- list(c("DRES1", "DRES2"), c("DRES1_all", "DRES2_all"), c("WB1", "WB2"))
  write_table(bind(lapply(comparisons, function(m) {
    models <- lapply(details[m], `[[`, "fit")
    estimate <- capture(lavTestLRT(models[[1]], models[[2]], method = "satorra.2000",
                                  A.method = "delta"))
    tab <- estimate$value
    data.frame(restricted = m[1], expanded = m[2],
               df = if (is.null(tab)) NA else tab[2, "Df diff"],
               chi_square = if (is.null(tab)) NA else tab[2, "Chisq diff"],
               p = if (is.null(tab)) NA else tab[2, "Pr(>Chisq)"],
               status = if (is.null(tab)) paste(estimate$warnings, collapse = " / ") else
                 "Scaled comparison; unit factor correlation lies at the boundary")
  })), "cfa_scaled_comparison")
  discriminant <- bind(lapply(details, function(entry) {
    relations <- entry$cfa_factor_correlations
    reliability <- entry$cfa_ave_reliability
    if (is.null(relations) || !nrow(relations)) return(NULL)
    relations$AVE1 <- reliability$AVE[match(relations$factor1, reliability$factor)]
    relations$AVE2 <- reliability$AVE[match(relations$factor2, reliability$factor)]
    relations$shared_variance <- relations$correlation^2
    relations$both_AVE_exceed_shared <- pmin(relations$AVE1, relations$AVE2) >
      relations$shared_variance
    relations
  }))
  write_table(discriminant, "cfa_discriminant_validity")
  htmt <- bind(lapply(combn(names(sections), 2, simplify = FALSE), function(pair) {
    first <- paste0("Q", sections[[pair[1]]])
    second <- paste0("Q", sections[[pair[2]]])
    use <- if ("DRES" %in% pair) dissent else rep(TRUE, nrow(d))
    x <- d[use, c(first, second)]
    x <- x[complete.cases(x), ]
    attempt <- capture(poly_reference(x))
    value <- if (is.null(attempt$value)) NA_real_ else {
      r <- abs(attempt$value)
      r1 <- r[first, first]
      r2 <- r[second, second]
      mean(r[first, second]) / sqrt(mean(r1[upper.tri(r1)]) * mean(r2[upper.tri(r2)]))
    }
    data.frame(construct1 = pair[1], construct2 = pair[2], n = nrow(x), HTMT = value,
               warnings = paste(unique(attempt$warnings), collapse = " / "))
  }))
  write_table(htmt, "ordinal_htmt")
  writeLines(capture.output(sessionInfo()), file.path(out, "cfa_session.txt"))
}
