"""The baseline, the architectures and the AI's prediction error, as one
committed table:
`reports/tables/architectures.csv`.

    python -m src.simulation.run_experiments      # the runs, writes outputs/
    python -m src.checks.architectures_table             # this table, from outputs/
"""

import pandas as pd

from src.checks.claims import TABLES
from src.simulation.run_experiments import K_VALUES, OUTPUTS_DIR, k_diagnostics, run_baseline


def build() -> pd.DataFrame:
    baseline = pd.concat([k_diagnostics(run_baseline(k_values=K_VALUES)[1]),
                          k_diagnostics(run_baseline(k_values=(11,), n_landscapes=40)[1])])
    error = pd.read_csv(OUTPUTS_DIR / "ai_prediction_error.csv")
    error = error.groupby(["tuned", "k", "n_train"], as_index=False).agg(
        rmse=("rmse", "mean"), sd_performance=("sd_f", "mean"), landscapes=("rmse", "size"))
    parts = {"baseline": baseline,
             "designs": pd.read_csv(OUTPUTS_DIR / "simulation_results.csv"),
             "temporary": pd.read_csv(OUTPUTS_DIR / "temporary_decentralization.csv"),
             "ai_error": error}
    out = pd.concat([t.assign(table=name) for name, t in parts.items()], ignore_index=True)
    out.insert(0, "table", out.pop("table"))
    return out


if __name__ == "__main__":
    table = build()
    table.to_csv(TABLES / "architectures.csv", index=False, float_format="%.5g",
                 lineterminator="\n")
    print(table[table["table"] == "baseline"].dropna(axis=1, how="all").to_string())
