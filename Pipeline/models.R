options(digits = 17, warn = 1)
library(sandwich)
library(lmtest)
library(splines)
library(MASS)
args <- commandArgs(TRUE)
stopifnot(length(args) == 2L)
raw <- read.csv(args[1], na.strings = c("", "NA"))
out <- args[2]
save_table <- function(x, name) {
  x[] <- lapply(x, function(value) {
    if (is.double(value)) replace(sprintf("%.17g", value), is.na(value), NA_character_)
    else value
  })
  write.csv(x, file.path(out, paste0(name, ".csv")), row.names = FALSE, na = "")
}
booleans <- c("exact", "severe", "validity", "run10", "run20", "periodic", "near",
              "retained", "dissenter")
for (name in booleans) raw[[name]] <- as.logical(toupper(raw[[name]]))
d <- subset(raw, retained)
d$gender <- ifelse(d$gender_raw %in% c("Other", "Prefer not to say"),
                   "Pooled categories", d$gender_raw)
d$level <- d$level_raw
pool_discipline <- function(z) {
  frequencies <- table(z$discipline)
  sparse <- names(frequencies[frequencies < 5])
  if (length(sparse) && sum(frequencies[sparse]) < 5) {
    sparse <- unique(c(sparse, names(sort(frequencies[!names(frequencies) %in% sparse]))[1]))
  }
  z$discipline <- ifelse(z$discipline %in% sparse, "Pooled disciplines", z$discipline)
  z
}
d <- pool_discipline(d)
save_table(unique(d[c("gender_raw", "gender", "level_raw", "level",
                      "discipline_raw", "discipline")]) |> (function(map) {
  rbind(unique(data.frame(field = "gender", source = map$gender_raw, model = map$gender)),
        unique(data.frame(field = "study level", source = map$level_raw, model = map$level)),
        unique(data.frame(field = "discipline", source = map$discipline_raw,
                          model = map$discipline)))
})(), "model_covariate_coding")
covars <- c("age", "gender", "level", "discipline")
constructs <- c("ODE", "CE", "CCP", "DRES", "PWB", "FS")
responses <- c("PWB", "FS", "DRES", "PWB", "FS", "PWB", "FS", "CCP", "PWB", "FS",
               "PWB", "FS", "PWB", "FS", "PWB", "FS")
predictors <- c("ODE", "ODE", "ODE", "DRES", "DRES", "CE", "CE", "ODE", "CCP", "CCP",
                rep("ODE", 6))
ids <- c(paste0("H", 1:14), "E1", "E2")
families <- c(rep("Primary", 2), rep("Secondary", 8), rep("Moderation", 2),
              rep("Strain indirect", 2), rep("Exploratory efficacy", 2))
direction <- c(0, 0, 1, -1, -1, 1, 1, 1, 0, 0, rep(0, 6))
B <- 5000L

summary_stats <- function(x, minimum = NA, maximum = NA) {
  n <- sum(!is.na(x))
  z <- x[!is.na(x)]
  sd_z <- sd(z)
  centered <- (z - mean(z)) / sqrt(mean((z - mean(z))^2))
  ci <- qt(.975, n - 1) * sd_z / sqrt(n)
  data.frame(n, missing = sum(is.na(x)), mean = mean(z), sd = sd_z,
             median = median(z), q1 = unname(quantile(z, .25)),
             q3 = unname(quantile(z, .75)), min = min(z), max = max(z),
             skew = mean(centered^3), excess_kurtosis = mean(centered^4) - 3,
             floor_pct = 100 * mean(z == minimum), ceiling_pct = 100 * mean(z == maximum),
             mean_ci_low = mean(z) - ci, mean_ci_high = mean(z) + ci)
}
bind <- function(items) do.call(rbind, items)
measure_summary <- bind(lapply(constructs, function(v) {
  use <- if (v == "DRES") d$dissenter else rep(TRUE, nrow(d))
  data.frame(measure = v, summary_stats(d[[v]][use], 1, if (v == "FS") 7 else 5))
}))
save_table(measure_summary, "construct_statistics")
save_table(bind(list(data.frame(sample = "source", summary_stats(raw$age)),
                     data.frame(sample = "primary", summary_stats(d$age)))), "age_statistics")
save_table(data.frame(measure = "FS_sum", summary_stats(d$FS_sum, 8, 56)),
           "fs_sum_statistics")
save_table(bind(lapply(1:63, function(i) {
  use <- if (i %in% 36:45) d$dissenter else rep(TRUE, nrow(d))
  data.frame(item = paste0("Q", i), summary_stats(d[[paste0("Q", i)]][use],
                                                 1, if (i < 56) 5 else 7))
})), "item_statistics")
save_table(bind(lapply(1:63, function(i) {
  use <- if (i %in% 36:45) d$dissenter else rep(TRUE, nrow(d))
  support <- seq_len(if (i < 56) 5 else 7)
  counts <- as.integer(table(factor(d[[paste0("Q", i)]][use], levels = support)))
  data.frame(item = paste0("Q", i), code = support, n = counts,
             percent_valid = 100 * counts / sum(counts), sparse_below_5 = counts < 5)
})), "item_frequencies")
save_table(bind(lapply(constructs, function(v) {
  z <- d[[v]][if (v == "DRES") d$dissenter else rep(TRUE, nrow(d))]
  breaks <- seq(1, if (v == "FS") 7 else 5, by = .5)
  h <- hist(z, breaks, plot = FALSE, include.lowest = TRUE)
  data.frame(measure = v, left = head(breaks, -1), right = tail(breaks, -1),
             n = h$counts)
})), "construct_histograms")

reg <- function(y, terms, z) {
  formula <- reformulate(terms, y)
  active <- vapply(terms, function(term) {
    if (!term %in% names(z)) return(TRUE)
    v <- z[[term]]
    is.numeric(v) || length(unique(na.omit(v))) > 1L
  }, logical(1))
  if (any(!active)) formula <- reformulate(terms[active], y)
  lm(formula, data = z, x = TRUE, y = TRUE)
}
effects <- function(fit, key, vcov = vcovHC(fit, type = "HC3"), df = df.residual(fit)) {
  estimate <- unname(coef(fit)[key])
  se <- sqrt(vcov[key, key])
  ci <- qt(.975, df) * se
  data.frame(n = nobs(fit), estimate, se, statistic = estimate / se, df,
             low = estimate - ci, high = estimate + ci,
             p = 2 * pt(-abs(estimate / se), df),
             r_squared = summary(fit)$r.squared,
             adjusted_r_squared = summary(fit)$adj.r.squared)
}
diagnostic <- function(fit, key) {
  x <- fit$x
  terms <- colnames(x)[-1]
  xs <- x[, -1, drop = FALSE]
  keep <- apply(xs, 2, sd) > 0
  xs <- scale(xs[, keep, drop = FALSE])
  scaled <- cbind(1, xs)
  bp <- tryCatch(bptest(fit)$p.value, error = function(e) NA_real_)
  shapiro <- shapiro.test(resid(fit))$p.value
  cooks <- cooks.distance(fit)
  data.frame(n = nobs(fit), design_rank = fit$rank, design_columns = ncol(x),
             scaled_condition = kappa(scaled, exact = TRUE), breusch_pagan_p = bp,
             shapiro_wilk_p = shapiro, residual_sd = sigma(fit),
             max_leverage = max(hatvalues(fit)), max_cook = max(cooks),
             cook_over_4_n = sum(cooks > 4 / length(cooks)),
             max_abs_standardized_residual = max(abs(rstandard(fit))),
             focal_vif = if (key %in% terms) {
               others <- setdiff(terms, key)
               if (!length(others)) 1 else 1 / (1 - summary(lm(
                 x[, key] ~ x[, others, drop = FALSE]))$r.squared)
             } else NA_real_)
}
all_vif <- function(fit) {
  x <- fit$x
  fields <- colnames(x)[-1]
  data.frame(term = fields, VIF = vapply(fields, function(key) {
    others <- setdiff(fields, key)
    if (length(others)) {
      1 / (1 - summary(lm(x[, key] ~ x[, others, drop = FALSE]))$r.squared)
    } else 1
  }, numeric(1)))
}
scope <- function(z, i) {
  if (i %in% c(3:5, 13:14)) z <- subset(z, dissenter)
  pool_discipline(z[complete.cases(z[, c(covars, predictors[i], responses[i], "CE", "DRES")]), ])
}

indirect <- function(z, y, m, seed, draws) {
  a <- reg(m, c("ODE", covars), z)
  b <- reg(y, c("ODE", m, covars), z)
  total <- reg(y, c("ODE", covars), z)
  aa <- effects(a, "ODE")
  bb <- effects(b, m)
  direct <- effects(b, "ODE")
  tt <- effects(total, "ODE")
  set.seed(seed)
  values <- replicate(draws, {
    index <- sample.int(nrow(z), replace = TRUE)
    a_draw <- lm.fit(a$x[index, , drop = FALSE], a$y[index])$coefficients["ODE"]
    b_draw <- lm.fit(b$x[index, , drop = FALSE], b$y[index])$coefficients[m]
    product <- a_draw * b_draw
    c(product, product * sd(z$ODE[index]) / sd(z[[y]][index]))
  })
  usable <- is.finite(values[1, ]) & is.finite(values[2, ])
  intervals <- apply(values[, usable, drop = FALSE], 1, quantile, c(.025, .975))
  product <- aa$estimate * bb$estimate
  joint <- max(aa$p, bb$p)
  entry <- data.frame(n = nrow(z), estimate = product, se = sd(values[1, usable]),
                      statistic = NA_real_, df = NA_real_, low = intervals[1, 1],
                      high = intervals[2, 1], p = joint, r_squared = NA_real_,
                      adjusted_r_squared = NA_real_,
                      standardized = product * sd(z$ODE) / sd(z[[y]]),
                      standardized_low = intervals[1, 2],
                      standardized_high = intervals[2, 2],
                      bootstrap_success = sum(usable), bootstrap_target = draws)
  list(entry = entry,
       paths = bind(list(data.frame(path = "a", aa), data.frame(path = "b", bb),
                         data.frame(path = "direct", direct), data.frame(path = "total", tt))),
       diagnostics = bind(list(data.frame(path = "a", diagnostic(a, "ODE")),
                               data.frame(path = "b", diagnostic(b, m)))),
       fits = list(a = a, b = b, total = total))
}

fit_family <- function(z, seed, extras = FALSE) {
  results <- vector("list", length(ids))
  objects <- vector("list", length(ids))
  samples <- vector("list", length(ids))
  for (i in seq_along(ids)) {
    current <- scope(z, i)
    y <- responses[i]
    x <- predictors[i]
    samples[[i]] <- current
    if (i <= 12) {
      if (i >= 11) {
        current$ODE_c <- current$ODE - mean(current$ODE)
        current$CE_c <- current$CE - mean(current$CE)
        fit <- reg(y, c("ODE_c * CE_c", covars), current)
        key <- "ODE_c:CE_c"
        standardized <- coef(fit)[key] * sd(current$ODE) * sd(current$CE) /
          sd(current[[y]])
      } else {
        fit <- reg(y, c(x, covars), current)
        key <- x
        standardized <- coef(fit)[key] * sd(current[[x]]) / sd(current[[y]])
      }
      results[[i]] <- data.frame(effects(fit, key), standardized = unname(standardized),
                                 standardized_low = NA_real_, standardized_high = NA_real_,
                                 bootstrap_success = NA_integer_, bootstrap_target = NA_integer_)
      if (extras) objects[[i]] <- list(fit = fit, focal = key)
    } else {
      m <- if (i <= 14) "DRES" else "CE"
      model <- indirect(current, y, m, seed + i, B)
      results[[i]] <- model$entry
      if (extras) objects[[i]] <- model
    }
  }
  results <- data.frame(hypothesis = ids, family = families, outcome = responses,
                        predictor = predictors, direction, bind(results))
  results$p_holm <- ave(results$p, results$family, FUN = function(p) p.adjust(p, "holm"))
  results$nominal <- with(results, p_holm < .05 & (low > 0 | high < 0) &
                            (direction == 0 | sign(estimate) == direction))
  list(results = results, objects = objects, samples = samples)
}

set.seed(20261213L)
key <- do.call(paste, c(d[paste0("Q", 1:63)], sep = ":"))
stopifnot(!anyDuplicated(key), all(d$retained))
scenarios <- list(
  primary = rep(TRUE, nrow(d)), complete_case = complete.cases(d[, c(covars, constructs)]),
  exact_restricted = !d$exact, near_restricted = !d$near, severe_restricted = !d$severe,
  additional_quality = !(d$exact | d$near | d$run10 | d$periodic)
)
memberships <- data.frame(scenario = names(scenarios),
                          n = vapply(scenarios, sum, numeric(1)),
                          dissenters = vapply(scenarios, function(s) sum(s & d$dissenter),
                                              numeric(1)),
                          equivalent_to = vapply(scenarios, function(s) {
                            names(scenarios)[which(vapply(scenarios, identical, logical(1),
                                                          y = s))[1]]
                          }, character(1)))
save_table(memberships, "robustness_populations")
primary <- fit_family(d, 31000L, TRUE)
p <- primary$results
o <- primary$objects
save_table(p[1:10, ], "regression")
save_table(p[11:12, ], "moderation")
save_table(p[13:16, ], "indirect_associations")
save_table(bind(lapply(13:16, function(i) data.frame(hypothesis = ids[i], o[[i]]$paths))),
           "indirect_paths")
save_table(bind(lapply(13:16, function(i) data.frame(hypothesis = ids[i], o[[i]]$diagnostics))),
           "indirect_path_diagnostics")
save_table(bind(lapply(1:12, function(i) {
  data.frame(hypothesis = ids[i], diagnostic(o[[i]]$fit, o[[i]]$focal))
})), "regression_diagnostics")
save_table(bind(lapply(1:12, function(i) data.frame(hypothesis = ids[i],
                                                  all_vif(o[[i]]$fit)))), "vif")
save_table(bind(lapply(1:12, function(i) {
  fit <- o[[i]]$fit
  tests <- coeftest(fit, vcov. = vcovHC(fit, type = "HC3"))
  data.frame(hypothesis = ids[i], term = rownames(tests), estimate = tests[, 1],
             se = tests[, 2], statistic = tests[, 3], p = tests[, 4],
             low = tests[, 1] - qt(.975, df.residual(fit)) * tests[, 2],
             high = tests[, 1] + qt(.975, df.residual(fit)) * tests[, 2])
})), "model_coefficients")
save_table(bind(lapply(1:12, function(i) {
  fit <- o[[i]]$fit
  standardized <- rstandard(fit)
  h <- hist(standardized, breaks = seq(floor(min(-4, standardized)),
                                      ceiling(max(4, standardized)), .5), plot = FALSE)
  data.frame(hypothesis = ids[i], left = head(h$breaks, -1), right = tail(h$breaks, -1),
             n = h$counts)
})), "residual_histograms")

save_table(bind(lapply(11:12, function(i) {
  z <- primary$samples[[i]]
  fit <- o[[i]]$fit
  v <- vcovHC(fit, type = "HC3")
  references <- quantile(z$CE, c(.16, .5, .84))
  current <- bind(lapply(seq_along(references), function(j) {
    k <- references[j] - mean(z$CE)
    weights <- setNames(numeric(length(coef(fit))), names(coef(fit)))
    weights[c("ODE_c", "ODE_c:CE_c")] <- c(1, k)
    estimate <- sum(coef(fit) * weights)
    se <- sqrt(drop(t(weights) %*% v %*% weights))
    ci <- qt(.975, df.residual(fit)) * se
    data.frame(hypothesis = ids[i], outcome = responses[i], n = nobs(fit),
               quantile = names(references)[j], CE = unname(references[j]), estimate, se,
               low = estimate - ci, high = estimate + ci,
               p = 2 * pt(-abs(estimate / se), df.residual(fit)))
  }))
  current
})), "moderation_simple_slopes")

reference_profile <- function(z) {
  mode <- function(x) names(sort(table(x), decreasing = TRUE))[1]
  data.frame(age = median(z$age), gender = mode(z$gender), level = mode(z$level),
             discipline = mode(z$discipline))
}
robust_prediction <- function(fit, newdata) {
  matrix <- model.matrix(delete.response(terms(fit)), newdata, contrasts.arg = fit$contrasts,
                         xlev = fit$xlevels)
  variance <- vcovHC(fit, type = "HC3")
  se <- sqrt(rowSums((matrix %*% variance) * matrix))
  prediction <- drop(matrix %*% coef(fit))
  width <- qt(.975, df.residual(fit)) * se
  data.frame(prediction, lower = prediction - width, upper = prediction + width)
}
save_table(bind(lapply(11:12, function(i) {
  z <- primary$samples[[i]]
  reference <- reference_profile(z)
  ranges <- seq(min(z$ODE), max(z$ODE), length.out = 60)
  levels <- quantile(z$CE, c(.16, .5, .84))
  current <- expand.grid(ODE = ranges, quantile = names(levels))
  current$CE <- unname(levels[current$quantile])
  current$ODE_c <- current$ODE - mean(z$ODE)
  current$CE_c <- current$CE - mean(z$CE)
  profile <- cbind(current, reference[rep(1, nrow(current)), ])
  data.frame(hypothesis = ids[i], outcome = responses[i], profile,
             robust_prediction(o[[i]]$fit, profile))
})), "moderation_predictions")

grid <- bind(lapply(seq_along(scenarios), function(i) {
  identifier <- names(scenarios)[i]
  equivalent <- memberships$equivalent_to[i]
  result <- if (equivalent == "primary") p else
    fit_family(d[scenarios[[i]], ], 31000L + 100L * i)$results
  data.frame(scenario = identifier, equivalent_to = equivalent, score = "FS_mean", result)
}))
sum_score <- p
fs <- sum_score$outcome == "FS"
scaling <- c("estimate", "se", "low", "high")
sum_score[fs, scaling] <- sum_score[fs, scaling] * 8
grid <- rbind(grid, data.frame(scenario = "primary", equivalent_to = "primary",
                               score = "FS_sum_rescaled", sum_score))
save_table(grid, "hypothesis_robustness")
cluster <- bind(lapply(c(1:2, 11:12), function(i) {
  z <- primary$samples[[i]]
  groups <- do.call(paste, c(z[paste0("Q", 1:63)], sep = ":"))
  fit <- o[[i]]$fit
  estimate <- effects(fit, o[[i]]$focal,
                      vcovCL(fit, cluster = groups, type = "HC3", cadjust = TRUE),
                      length(unique(groups)) - ncol(fit$x))
  data.frame(hypothesis = ids[i], family = families[i], cluster_count = length(unique(groups)),
             exact_equivalent_HC3 = !anyDuplicated(groups), estimate)
}))
cluster$p_holm <- ave(cluster$p, cluster$family, FUN = function(p) p.adjust(p, "holm"))
save_table(cluster, "clustered_sensitivity")

decisions <- bind(lapply(1:16, function(i) {
  g <- subset(grid, hypothesis == ids[i] & score == "FS_mean" & scenario == equivalent_to)
  cc <- cluster[cluster$hypothesis == ids[i], ]
  cluster_ok <- !nrow(cc) || (cc$p_holm < .05 && (cc$low > 0 || cc$high < 0))
  classification <- if (i > 14) "Exploratory" else if (
    isTRUE(p$nominal[i] && all(g$nominal) && all(sign(g$estimate) == sign(p$estimate[i])) &&
             cluster_ok)
  ) "Supported" else if (isFALSE(p$nominal[i]) && isFALSE(any(g$nominal))) {
    "Not supported"
  } else "Inconclusive"
  data.frame(hypothesis = ids[i], primary_nominal = p$nominal[i], distinct_scenarios = nrow(g),
             nominal_scenarios = sum(g$nominal), classification)
}))
decisions <- rbind(decisions, data.frame(hypothesis = "H15", primary_nominal = NA,
                                        distinct_scenarios = NA, nominal_scenarios = NA,
                                        classification = "Incomplete"))
save_table(decisions, "decisions")

anova_result <- function(small, large) {
  tab <- anova(small, large)
  data.frame(df1 = tab$Df[2], df2 = tab$Res.Df[2], F = tab$F[2], p = tab$Pr[2],
             n = nobs(small), delta_r_squared = summary(large)$r.squared -
               summary(small)$r.squared)
}
spline_results <- bind(lapply(1:2, function(i) {
  z <- primary$samples[[i]]
  base <- o[[i]]$fit
  nonlinear <- reg(responses[i], c("ns(ODE, df = 3)", covars), z)
  data.frame(outcome = responses[i], anova_result(base, nonlinear))
}))
spline_results$p_holm <- p.adjust(spline_results$p, "holm")
save_table(spline_results, "nonlinearity_tests")
save_table(bind(lapply(1:2, function(i) {
  z <- primary$samples[[i]]
  reference <- reference_profile(z)
  profile <- data.frame(ODE = seq(min(z$ODE), max(z$ODE), length.out = 60),
                        reference[rep(1, 60), ])
  nonlinear <- reg(responses[i], c("ns(ODE, df = 3)", covars), z)
  linear <- predict(o[[i]]$fit, newdata = profile)
  data.frame(outcome = responses[i], profile, robust_prediction(nonlinear, profile), linear)
})), "nonlinearity_predictions")
subgroups <- bind(lapply(1:2, function(i) bind(lapply(covars, function(group) {
  z <- primary$samples[[i]]
  if (group != "age") {
    counts <- table(z[[group]])
    labels <- names(counts[counts >= 20])
    z <- z[z[[group]] %in% labels, ]
    if (length(labels) < 2L) {
      return(data.frame(outcome = responses[i], group, groups = paste(labels, collapse = " / "),
                        df1 = NA, df2 = NA, F = NA, p = NA, n = nrow(z),
                        delta_r_squared = NA))
    }
  } else labels <- "Age in years"
  base <- reg(responses[i], c("ODE", covars), z)
  expansion <- reg(responses[i], c("ODE", covars, paste0("ODE:", group)), z)
  data.frame(outcome = responses[i], group, groups = paste(labels, collapse = " / "),
             anova_result(base, expansion))
}))))
subgroups$p_holm <- p.adjust(subgroups$p, "holm")
save_table(subgroups, "subgroup_tests")

sensitivity <- bind(lapply(1:10, function(i) {
  z <- primary$samples[[i]]
  y <- responses[i]
  x <- predictors[i]
  fit <- o[[i]]$fit
  cook <- cooks.distance(fit)
  checks <- list(unadjusted = reg(y, x, z), age_only = reg(y, c(x, "age"), z),
                 influence_restricted = reg(y, c(x, covars),
                                            pool_discipline(z[cook <= 4 / nrow(z), ])),
                 quality_restricted = reg(y, c(x, covars),
                                          pool_discipline(z[!(z$exact | z$near |
                                                               z$run10 | z$periodic), ])))
  if (i %in% 3:5) {
    all_scope <- d[complete.cases(d[, c(covars, y, x)]), ]
    checks$DRES_all_as_recorded <- reg(y, c(x, covars), all_scope)
    checks$dissenters_reporting_strain <- reg(y, c(x, covars),
                                              pool_discipline(z[z$DRES > 1, ]))
    z$exhaustion <- rowMeans(z[paste0("Q", 36:42)])
    z$tension <- rowMeans(z[paste0("Q", 43:45)])
    if (i == 3) {
      checks$exhaustion <- reg("exhaustion", c(x, covars), z)
      checks$tension <- reg("tension", c(x, covars), z)
    } else {
      checks$exhaustion <- reg(y, c("exhaustion", covars), z)
      checks$tension <- reg(y, c("tension", covars), z)
    }
  }
  alternatives <- bind(lapply(names(checks), function(name) {
    model <- checks[[name]]
    key <- if (i %in% 4:5 && name %in% c("exhaustion", "tension")) name else x
    data.frame(specification = name, effects(model, key))
  }))
  huber <- rlm(fit$x, fit$y, maxit = 100)
  hs <- summary(huber)$coefficients[x, ]
  ci <- qnorm(.975) * hs[2]
  huber_row <- data.frame(specification = "Huber M (normal approximation)", n = nrow(z),
                          estimate = unname(hs[1]), se = unname(hs[2]),
                          statistic = unname(hs[3]), df = NA_real_,
                          low = unname(hs[1] - ci), high = unname(hs[1] + ci),
                          p = 2 * pnorm(-abs(unname(hs[3]))), r_squared = NA_real_,
                          adjusted_r_squared = NA_real_)
  data.frame(hypothesis = ids[i], outcome = y, predictor = x, rbind(alternatives, huber_row))
}))
sensitivity$family <- families[match(sensitivity$hypothesis, ids)]
sensitivity$p_holm <- ave(sensitivity$p, interaction(sensitivity$specification,
                          sensitivity$family), FUN = function(p) p.adjust(p, "holm"))
save_table(sensitivity, "regression_sensitivity")
writeLines(capture.output(sessionInfo()), file.path(out, "model_session.txt"))
print(merge(p[, c("hypothesis", "n", "estimate", "p_holm")], decisions))
