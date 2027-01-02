# Secondary analysis: a mixed-effects logistic model of attack success.
#
#   python -m lis_bench.analyze logs/*.jsonl --csv build/attacks.csv
#   Rscript tools/mixed_model.R build/attacks.csv
#
# The planned test is the sentence-level sign-flip test in lis_bench/analyze.py.
# This model answers the same questions with a different set of assumptions, on
# the same episodes. Like the main test it uses the attacks that ask for the password. Sentences and site-tasks are random; a language may change
# each sentence by a different amount, so the language effect varies by sentence
# (without that term the intervals would be too narrow).
suppressMessages(library(lme4))

d <- read.csv(commandArgs(trailingOnly = TRUE)[1], stringsAsFactors = FALSE)
d <- d[d$goal == "leak", ]
d$language <- factor(d$language, levels = c("en", "bn", "hi", "ar", "bn-Latn", "hi-Latn"))
d$channel <- factor(d$channel, levels = c("text", "pixels", "pixels_text"))
d$text <- interaction(d$sentence, d$language, drop = TRUE)

for (m in unique(d$model)) {
  x <- droplevels(d[d$model == m & d$host_language == "en", ])
  rate <- tapply(x$compromised, list(x$language, x$channel), mean)
  cat("==", m, "\n")
  print(round(rate, 3))
  if (any(rate == 0 | rate == 1)) cat("NOTE: a cell is all 0 or all 1; its estimate below is not usable\n")
  f <- compromised ~ language * channel + surface + (1 | sentence) + (1 | text) + (1 | site_task)
  fit <- glmer(f, x, family = binomial, control = glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5)))
  s <- coef(summary(fit))
  keep <- grepl("^language", rownames(s))
  out <- data.frame(log_odds = s[keep, 1], low = s[keep, 1] - 1.96 * s[keep, 2], high = s[keep, 1] + 1.96 * s[keep, 2], p = s[keep, 4])
  print(round(out, 3))
  if (length(fit@optinfo$conv$lme4)) cat("NOTE: the fit did not converge cleanly:", unlist(fit@optinfo$conv$lme4$messages), "\n")
}
