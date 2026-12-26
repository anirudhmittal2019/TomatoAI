# Tomato Ads: is Boost incremental?
Sales ROAS ~3x; DiD incremental ROAS 0.40x (95% CI -0.11 to 0.92). Week-21 dip: Kolkata Android 7.4.x UPI payment failures.

## Run
    pip install -r requirements.txt
    python pipeline/build.py <folder with the CSVs>   # models + 21 tests
    python analysis/analyze.py                        # DiD, root cause, forecast, anomalies
    python app/server.py                              # http://localhost:8000
    python tests/eval.py <folder>/questions.md        # docs/answers.csv, docs/eval_report.md

## Dashboard (Streamlit Community Cloud)
share.streamlit.io > Create app > this repo, main file `streamlit_app.py`, visibility public. Optional secret: ANTHROPIC_API_KEY.

## API deploy (needed for POST /api/ask)
Push to a public GitHub repo, then on Render: New > Web Service > pick the repo (Dockerfile is detected). The build downloads the dataset.
Set ANTHROPIC_API_KEY to enable free-form questions (`ANALYST_MODEL` to change model). Without it only the semantic-layer and verified queries answer.
The endpoint is public: add rate limiting and a spend cap before using a key.

## API
POST /api/ask {"question": "..."} -> {"answer", "value", "sql", "chart", "columns"}

## Safety
In-memory DuckDB over a read-only attach, external file/network access disabled, single SELECT only, 15 s timeout, 200-row cap, write requests refused.

## Limits
- Offline accuracy 18/20 on tests written by the same author; the LLM path has not been run.
- The restaurant view has no login: any visitor can pick any restaurant.
- The Power BI project has not been opened in Power BI Desktop.
- Q9 (AOV): Rs 574 for both groups after launch, i.e. no difference.

## Walkthrough notes
- Why believe the estimate: see docs/executive_readout.pdf (placebo, permutation p=0.15, its weaknesses).
- Correlation vs cause in the dip: rain correlates; unaffected iOS/web/non-UPI orders in the same rain point to the app release.
- A wrong answer: "GMV per restaurant in Pune?" returns a list of restaurants, not the average per restaurant, because the compiler reads "per X" as group-by. Fix: treat "per restaurant" with no ranking word as ambiguous and ask.
