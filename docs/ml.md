# Machine learning in Ukoala

Ukoala uses four small models. Each one learns from a single learner's own
practice data, and each starts from a sensible beginner default so it works on
day one and personalises as evidence comes in. All are plain numpy (plus
scikit-learn for the chord classifier) under `src/koa/ml/`.

| Model | File | Learns from | Used for |
|---|---|---|---|
| Tempo / accuracy model | `ml/tempo.py` | Strum Arcade and Chord Drop rounds (tempo, hits, notes) | Choosing lesson tempos, Chord Drop "sweet-spot" tempo |
| Switch learning curve | `ml/learning_curve.py` | Switching drill sessions | Personal switch targets, progress forecasts |
| Memory model (HLR) | `ml/memory.py` | Practice event log | Coach's pick review, memory strength, the daily "focus" quest |
| Chord recogniser | `ml/recognition.py` | Synthetic chords + the learner's calibration takes | Ear Trainer, mic-checked Journey tasks |

`ml/personal.py` connects these models to the Journey. `ml/adaptive.py` (the
Coach page) is rule-based and is not one of the models.

## Tempo model: Bayesian logistic regression

`P(hit) = sigmoid(w0 + w1 · (bpm − 80) / 20)`, fitted per strumming pattern by
MAP (Newton's method) with a Gaussian prior.

- **Prior:** a typical beginner (~75% at 80 BPM). One lucky round can't
  produce an extreme curve.
- **Partial pooling:** a fit across all patterns becomes each pattern's prior
  mean, so Island Strum practice informs Folk Strum.
- **Recency weighting:** each older round counts 15% less.
- **Use:** the fitted curve is inverted to find the tempo predicted to give
  ~80% accuracy (arcade) or ~85% (strum practice). The result is kept within
  ±20 BPM of the plan, so the lesson still makes sense. Tuning starts after 2
  rounds of a pattern, or 3 overall.

## Switch learning curve: power law of practice

`log(switches/min) = a + b · log(session number)`, fitted with conjugate
Bayesian linear regression (Gaussian prior, known noise).

- Gives a prediction *with an interval* for the next session. The personal
  target is the prediction plus 5%.
- Pooled across drills the same way as the tempo model.
- Forecasts how many more sessions it takes to reach a speed (shown in the
  insights panel).

## Memory model: half-life regression

From Settles & Meeder (2016), *A Trainable Spaced Repetition Model for
Language Learning*. Each item (`chord:F`, `change:Am-C`, `pattern:island`) has
half-life `h = 2^(θ·x)` with `x = [1, √(1+good), √(1+bad)]`. Predicted recall
after `t` days is `2^(−t/h)`.

- `θ` is learned by gradient descent from the event log. Every repeat practice
  is a training example: the gap since the last practice, plus how it went.
- The regulariser pulls `θ` toward a default schedule rather than toward zero,
  so with no data a new item fades in about a day.
- **Changes from the paper:** observed recall is clipped to 5–95%, and the
  half-life term is compared in log space. Outcomes here are single-session
  scores, and without these changes a perfect score after one day implies an
  infinite half-life and swamps the fit.
- **Event outcomes:**
  - Arcade and Chord Drop: accuracy for the strum pattern.
  - Chord Drop in 🎤 mode: for each chord change, whether its first strum landed on
    time; for each chord, whether the recogniser heard it right.
  - Switching: score relative to the learner's own predicted score, so a
    normal beginner session counts as good.
  - Ear checks: right or wrong.
  - Ticking a chord task: a weaker self-reported success.

## Chord recogniser: personalised classifier

Logistic regression on 12-bin chroma, blended with exact chord templates.
Originally it was trained only on synthetic audio.

- **Calibration** (Ear Trainer → *Teach Ukoala your ukulele*): the learner
  records 3 takes per chord. These are added to training with 5× weight.
- **Evaluation:** 5-fold cross-validation on the learner's own recordings
  compares the synthetic-only model with the personalised one. Every clip is
  judged by a model that did not train on it. Both numbers are shown in the
  app.
- Only the 12-number chroma of each take is stored, never audio.

## Honest limits

- On a simulated ukulele tuned 45 cents off, the synthetic-only model scored
  47% and the personalised model 100% on held-out takes. That result is from
  simulated recordings. Real-world accuracy is whatever the app's calibration
  report says on your own instrument.
- All models are single-user and need a handful of sessions before their
  output differs much from the defaults.
- Self-reported ticks are a weak signal. The memory model trusts measured
  results (drills, arcade, mic checks) more because those carry real scores.
