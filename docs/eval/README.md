# Complaint labelling (Hemant)

`complaint_labels.csv` holds 100 complaints sampled with a fixed seed from
`qkpi_silver.customer_complaints`. The generator's own category is **not** in the
sheet, so the labels are blind.

Fill the `label` column with exactly one of:

`leakage`, `dimensional`, `surface_damage`, `noise_vibration`, `pressure_loss`

Then run `notebooks/06_classify_complaints` (or `scripts/run_local.py`). The evaluation
refuses unknown values instead of counting them as errors. Results go to
`results/ai_eval_*.csv`; `generator_answer_key` in those files shows how often your
labels agree with the categories the generator intended.
