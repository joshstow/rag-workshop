"""Generate sample_notes/week4_bias_variance.pdf from the text below.

The notes are original, written for the workshop. Each section is placed on a
fixed page so that citations such as [week4_bias_variance.pdf, p.2] are stable.

Usage (from the repo root):
    pip install -r requirements-dev.txt
    python scripts/make_sample_pdf.py

Only the core PDF fonts are used, so the text must stay within Latin-1
(no Greek letters or en dashes: write "lambda", "sigma²" and "-").
"""

from datetime import datetime, timezone
from pathlib import Path

from fpdf import FPDF

OUT = Path(__file__).resolve().parent.parent / "sample_notes" / "week4_bias_variance.pdf"
HEADER = "Introduction to Machine Learning - Week 4"

# Each inner list is one PDF page. Blocks are (kind, text) with kind in
# {"title", "h", "p", "bullet", "formula"}.
PAGES = [
    [
        ("title", "Week 4: The Bias-Variance Trade-off"),
        ("p", "Lecture notes, sample module written for the \"Chat With Your Lecture Notes\" workshop."),
        ("h", "4.1 Recap: where does prediction error come from?"),
        ("p", "In Week 3 we saw that a model can fail in two opposite ways: it can underfit (too simple to "
              "capture the pattern) or overfit (so flexible that it learns the noise in the training data). "
              "This week we make that idea precise. We imagine training the same kind of model many times, "
              "each time on a different random training set drawn from the same process, and ask how its "
              "predictions for a fixed new input would behave."),
        ("p", "Two things can go wrong. The predictions could be wrong on average, or they could be "
              "scattered widely from one training set to the next. These are bias and variance."),
        ("h", "4.2 Bias"),
        ("p", "Bias is the error that comes from the assumptions built into the model. Formally, it is the "
              "difference between the model's average prediction (averaged over many training sets) and the "
              "true value."),
        ("p", "A model with high bias is too simple: it makes the same kind of mistake whatever data it is "
              "given. Fitting a straight line to data that follows a curve is the classic example. Collecting "
              "more data does not help, because a straight line still cannot bend."),
        ("bullet", "High bias = underfitting: high training error and high validation error."),
        ("bullet", "Typical high-bias models: linear models on non-linear data, very shallow decision trees, "
                   "k-nearest neighbours with a very large k."),
    ],
    [
        ("h", "4.3 Variance"),
        ("p", "Variance is the error that comes from the model being too sensitive to the particular training "
              "set it saw. If we retrained on a slightly different sample, a high-variance model would give "
              "noticeably different predictions."),
        ("p", "A model with high variance is too flexible: it chases the random noise in its training data. "
              "A degree-15 polynomial fitted to 20 points is a good example. It passes close to every point "
              "but swings wildly in between."),
        ("bullet", "High variance = overfitting: low training error but much higher validation error."),
        ("bullet", "Typical high-variance models: very deep decision trees, k-nearest neighbours with k = 1, "
                   "large neural networks trained on small data sets without regularisation."),
        ("h", "4.4 The bias-variance trade-off"),
        ("p", "For squared-error loss, the expected error of a model on a new input can be split into three "
              "parts:"),
        ("formula", "Expected error = Bias² + Variance + Irreducible noise (sigma²)"),
        ("p", "The irreducible noise comes from randomness in the data itself, so no model can remove it. "
              "The other two terms depend on our choice of model, and they pull in opposite directions."),
        ("p", "As we make a model more complex (more parameters, higher polynomial degree, deeper trees, "
              "weaker regularisation), its bias goes down because it can represent more shapes, but its "
              "variance goes up because it has more freedom to fit noise. Making a model simpler does the "
              "reverse. This tension is called the bias-variance trade-off."),
        ("p", "If we plot error against model complexity, bias² falls, variance rises, and their sum (the "
              "total test error) forms a U shape. The best model sits at the bottom of the U: complex enough "
              "to capture the real pattern, but not so complex that it memorises the noise. Training error, "
              "by contrast, usually keeps falling as complexity increases, which is why training error alone "
              "is a poor guide to choosing a model."),
    ],
    [
        ("h", "4.5 Examples of the trade-off in practice"),
        ("p", "Many hyperparameters are really a dial between bias and variance:"),
        ("bullet", "Polynomial degree: low degree = high bias; high degree = high variance."),
        ("bullet", "k in k-nearest neighbours: large k averages over many neighbours, giving smooth, "
                   "high-bias predictions; k = 1 copies the nearest point exactly, giving high variance."),
        ("bullet", "Decision tree depth: a stump (depth 1) has high bias; a fully grown tree has high variance."),
        ("bullet", "Regularisation strength lambda: a large lambda forces small weights and a simpler model "
                   "(more bias, less variance); lambda = 0 removes the penalty (less bias, more variance)."),
        ("bullet", "Training time for neural networks: stopping early keeps the effective complexity low; "
                   "training for much longer can increase variance."),
        ("h", "Worked example"),
        ("p", "Suppose we fit polynomials of degree 1, 4 and 15 to 30 noisy points generated from a smooth "
              "curve. Degree 1 has a training error of 0.42 and a validation error of 0.45: both high, small "
              "gap, so high bias. Degree 15 has a training error of 0.03 but a validation error of 0.91: a huge "
              "gap, so high variance. Degree 4 has a training error of 0.11 and a validation error of 0.14. It "
              "has the lowest validation error, so it is the best balance of the three."),
        ("p", "Note that we chose between the models using the validation error, never the training error "
              "and never the test set."),
    ],
    [
        ("h", "4.6 Managing the trade-off"),
        ("bullet", "Use a validation set or k-fold cross-validation to find the complexity with the lowest "
                   "validation error (the bottom of the U)."),
        ("bullet", "More training data mainly reduces variance. It helps an overfitting model, but does little "
                   "for an underfitting one."),
        ("bullet", "Regularisation and early stopping reduce variance at the cost of a little extra bias."),
        ("bullet", "Better features or a more flexible model reduce bias."),
        ("bullet", "Ensembles: bagging (for example random forests) averages many high-variance models to cut "
                   "variance; boosting combines many high-bias models to cut bias."),
        ("h", "4.7 A modern twist"),
        ("p", "Very large neural networks sometimes behave unexpectedly: as the number of parameters grows far "
              "beyond the number of training examples, test error can fall again after the classic U shape. "
              "This is called double descent. It does not overturn the trade-off, but it shows that "
              "\"complexity\" is more subtle than simply counting parameters. It is not examinable this year."),
        ("h", "4.8 Summary"),
        ("bullet", "Expected error = bias² + variance + irreducible noise."),
        ("bullet", "Bias: error from overly simple assumptions (underfitting)."),
        ("bullet", "Variance: error from sensitivity to the training set (overfitting)."),
        ("bullet", "Increasing complexity lowers bias but raises variance; the best model balances the two."),
        ("bullet", "Choose complexity with validation data, not training error."),
        ("p", "Exam tip: be able to draw the U-shaped test error curve with bias² and variance labelled, and "
              "explain which way each hyperparameter in 4.5 moves the balance."),
    ],
]


class NotesPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "I", 9)
        self.set_text_color(110)
        self.cell(0, 8, HEADER, align="L")
        self.ln(12)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(110)
        self.cell(0, 10, f"Page {self.page_no()} of {{nb}}", align="C")


def build(out=OUT):
    pdf = NotesPDF(format="A4")
    pdf.set_title("Week 4: The Bias-Variance Trade-off (sample notes)")
    pdf.set_author("Chat With Your Lecture Notes workshop")
    pdf.set_creation_date(datetime(2026, 11, 1, tzinfo=timezone.utc))  # fixed, so rebuilds are identical
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.set_margins(20, 15, 20)

    for page in PAGES:
        pdf.add_page()
        for kind, text in page:
            pdf.set_text_color(0)
            if kind == "title":
                pdf.set_font("Helvetica", "B", 18)
                pdf.multi_cell(0, 9, text)
                pdf.ln(2)
            elif kind == "h":
                pdf.ln(3)
                pdf.set_font("Helvetica", "B", 13)
                pdf.multi_cell(0, 7, text)
                pdf.ln(1)
            elif kind == "p":
                pdf.set_font("Helvetica", "", 11)
                pdf.multi_cell(0, 5.5, text)
                pdf.ln(2)
            elif kind == "bullet":
                pdf.set_font("Helvetica", "", 11)
                pdf.set_x(pdf.l_margin + 4)
                pdf.multi_cell(0, 5.5, "-  " + text, align="L")
                pdf.ln(1)
            elif kind == "formula":
                pdf.set_font("Courier", "B", 11)
                pdf.multi_cell(0, 7, text, align="C")
                pdf.ln(2)
            else:
                raise ValueError(f"unknown block kind {kind!r}")

    if pdf.page_no() != len(PAGES):
        raise RuntimeError(f"content overflowed: expected {len(PAGES)} pages, got {pdf.page_no()}")
    pdf.output(str(out))
    print(f"Wrote {out} ({len(PAGES)} pages)")


if __name__ == "__main__":
    build()
