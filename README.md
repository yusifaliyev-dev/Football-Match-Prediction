# Premier League Match Prediction

How well can a team's recent form predict its next match? This project uses **4,180 Premier League matches across 11 seasons** to estimate goals, predict match outcomes, and assess whether both teams will score.

[Explore the notebook](football_prediction_project.ipynb) · [View the Streamlit code](app.py)

## Predictions

| Task | Output | Selected model |
| --- | --- | --- |
| Goals | Separate home and away goal estimates | Linear Regression |
| Match outcome | Home win, draw, or away win | Logistic Regression |
| Both teams to score (BTTS) | Yes or no, using a probability threshold of 0.52 | Logistic Regression |

The two goal estimates can be added to estimate total goals or rounded to suggest a scoreline. The outcome classifier makes its own prediction, so it may disagree with the rounded score.

## Approach

For each team, the notebook calculates average goals scored, goals conceded, points, and win rate over its previous five matches. It shifts the match history by one game before calculating these averages to exclude the current result.

Matches are split by date. The first **3,343 matches** form the training set. The remaining **837 matches**, played from April 6, 2024 to May 24, 2026, form the test set. The notebook tunes the BTTS threshold on the last 20% of the training period.

## Results

| Classification task | Model | Accuracy | Macro F1 |
| --- | --- | ---: | ---: |
| Match outcome | Logistic Regression | 49.9% | **0.469** |
| Match outcome | Random Forest | **50.3%** | 0.456 |
| BTTS | Logistic Regression | **56.9%** | **0.516** |
| BTTS | Random Forest | 54.1% | 0.479 |

Random Forest had slightly higher match accuracy, but Logistic Regression identified **56 of 211 draws**, compared with 38 for Random Forest. The notebook selects classifiers by macro F1, which gives each class equal weight.

| Goal prediction model | MAE | RMSE |
| --- | ---: | ---: |
| Linear Regression | **0.905** | **1.137** |
| Random Forest | 0.912 | 1.143 |

Errors are averaged across the home and away models. Linear Regression missed by about **0.91 goals per team** on average. Exact scorelines remain uncertain.

The notebook uses these test results to select models. A later, untouched season would provide an independent check of their performance.

## Run locally

### 1. Clone the repository and install dependencies

```bash
git clone https://github.com/yusifaliyev-dev/Football-Match-Prediction.git
cd Football-Match-Prediction
python -m pip install jupyterlab pandas numpy matplotlib seaborn scikit-learn joblib streamlit
```

### 2. Prepare the data and train the models

The notebook expects `data/premier_league_11seasons.csv`. If the CSV is in the project root, create a folder named `data` and copy the CSV into it.

```bash
python -m jupyterlab
```

Open `football_prediction_project.ipynb` and run the cells in order through the model export step. This creates `goals_model.pkl`, `outcome_model.pkl`, and `btts_model.pkl`.

The optional player analysis uses `data/top_scorers.csv` and `data/squads.csv`. Skip those cells if the files are unavailable.

### 3. Start the Streamlit app

From a second terminal in the project folder, run

```bash
python -m streamlit run app.py
```

## Author

[Yusif Aliyev](https://github.com/yusifaliyev-dev) · Computer Science student at Khazar University

