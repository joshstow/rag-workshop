# Introduction to Machine Learning: Week 3

## Overfitting, underfitting and how to spot them

*Lecture notes, sample module written for the "Chat With Your Lecture Notes" workshop.*

---

## 3.1 What are we actually trying to do?

When we train a model, we are not really interested in how well it does on the training data. We already know the answers for those examples! What we care about is **generalisation**: how well the model performs on new data it has never seen before.

The training data is only a sample from some bigger, unknown process. A good model learns the underlying pattern in that process. A bad model either misses the pattern or learns the quirks of the particular sample it was given.

Key definitions:

- **Training error**: the average error on the examples used to fit the model.
- **Generalisation error** (or test error): the expected error on new examples drawn from the same process.
- **Generalisation gap**: the difference between the two. A large gap is a warning sign.

## 3.2 Overfitting

A model **overfits** when it fits the training data too closely, including the random noise, so that it performs well on the training set but badly on new data.

A useful picture: imagine fitting a curve through 10 noisy points that roughly follow a straight line. A degree-9 polynomial can pass through every single point exactly, giving zero training error. But between the points it wiggles wildly, and its predictions for new inputs are terrible. It has *memorised* the data rather than *learnt* from it.

Signs of overfitting:

1. Training error is very low, but validation error is much higher.
2. Validation error starts to **rise** while training error keeps falling as training goes on.
3. The model is very sensitive to small changes in the training set: retrain on a slightly different sample and you get a very different model.

Common causes:

- The model is too complex for the amount of data (too many parameters, too deep a tree, too high a polynomial degree).
- Too little training data.
- Training for too long without any checks.
- Noisy labels that the model tries to explain.

## 3.3 Underfitting

A model **underfits** when it is too simple to capture the real pattern. Both training error and validation error are high, and they are close together.

Example: fitting a straight line to data that clearly follows a curve. No matter how much data you add, a straight line cannot bend, so the error stays high.

Signs of underfitting:

- High training error.
- Validation error is similar to training error (small gap), but both are poor.
- Adding more data does not help much.

Fixes usually involve giving the model more capacity: more features, a more flexible model, or less regularisation.

> **Link to Week 4:** overfitting and underfitting are two ends of the **bias–variance trade-off**. Underfitting models have high bias; overfitting models have high variance. We'll make this precise next week.

## 3.4 Train, validation and test sets

To measure generalisation honestly, we split our data into three parts:

| Set | Used for | Typical share |
|---|---|---|
| Training set | fitting the model's parameters | 60–80% |
| Validation set | choosing hyperparameters and comparing models | 10–20% |
| Test set | one final, unbiased estimate of performance | 10–20% |

The golden rule: **the test set is touched once, at the very end.** If you keep checking the test set while tuning, you are quietly fitting to it, and your reported score will be too optimistic.

When data is scarce, use **k-fold cross-validation**: split the data into k parts, train on k−1 of them and validate on the remaining one, rotate k times and average the scores. A common choice is k = 5 or k = 10.

## 3.5 Tools for reducing overfitting

- **More data.** The single most reliable fix, if you can get it.
- **Simpler models.** Fewer parameters, shallower trees, lower polynomial degree.
- **Regularisation.** Add a penalty for complexity to the loss function.
  - *L2 regularisation* (ridge) adds λ times the sum of squared weights. It shrinks weights smoothly towards zero.
  - *L1 regularisation* (lasso) adds λ times the sum of absolute weights. It can set some weights exactly to zero, which acts as feature selection.
  - The strength λ is a hyperparameter, chosen using the validation set.
- **Early stopping.** Monitor validation error during training and stop when it stops improving.
- **Dropout** (neural networks). Randomly switch off a fraction of neurons during each training step, so the network cannot rely on any single path.
- **Data augmentation.** Create extra training examples by transforming existing ones, such as flipping or cropping images.

## 3.6 Summary

- Generalisation, not training accuracy, is the goal.
- Overfitting: low training error, high validation error, large gap.
- Underfitting: both errors high, small gap.
- Keep a separate validation set for tuning and a test set for the final check.
- Regularisation, early stopping and more data are the main defences against overfitting.

**Exam tip:** be ready to sketch training and validation error against model complexity, and label the underfitting and overfitting regions.
