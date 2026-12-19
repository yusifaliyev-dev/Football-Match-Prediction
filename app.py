"""Premier League Predictor - a small Streamlit front end for the notebook."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

from core import ui
from core.data import get_data, get_overview, get_team_names, get_team_states
from core.model import MatchInput, predict_match
from core.odds import estimate_market
from core.people import POSITIONS, position_counts, seasons, squad, team_goals, teams, top_scorers

st.set_page_config(
    page_title="Premier League Predictor",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(ui.CSS, unsafe_allow_html=True)


def form_table(prediction) -> None:
    home, away = prediction.home_state, prediction.away_state
    rows = [
        ("Goals for (avg)", f"{home.avg_goals_for:.2f}", f"{away.avg_goals_for:.2f}"),
        ("Goals against (avg)", f"{home.avg_goals_against:.2f}", f"{away.avg_goals_against:.2f}"),
        ("Win rate (last 5)", f"{home.avg_win * 100:.0f}%", f"{away.avg_win * 100:.0f}%"),
        ("Points (avg)", f"{home.avg_points:.2f}", f"{away.avg_points:.2f}"),
        ("Elo", f"{home.elo:.0f}", f"{away.elo:.0f}"),
    ]
    st.dataframe(
        {"": [row[0] for row in rows], home.name: [row[1] for row in rows], away.name: [row[2] for row in rows]},
        hide_index=True,
        width="stretch",
    )


def predictor() -> None:
    st.markdown(
        ui.section("Match predictor", "Eleven seasons of results, form, Elo and the closing odds."),
        unsafe_allow_html=True,
    )

    names = get_team_names()
    states = get_team_states()
    data = get_data()

    left, right, action = st.columns([1, 1, 0.55])
    home = left.selectbox("Home team", names, index=names.index("Arsenal"))
    away = right.selectbox("Away team", names, index=names.index("Liverpool"))

    market = estimate_market(states[home], states[away], data.home_goals, data.away_goals)

    with st.expander("Bookmaker odds", expanded=False):
        st.caption("Leave the estimated prices or type your own.")
        o1, o2, o3, o4, o5 = st.columns(5)
        odds_h = o1.number_input("Home", min_value=1.01, max_value=60.0, value=market["odds_h"], step=0.01, key=f"oh{home}{away}")
        odds_d = o2.number_input("Draw", min_value=1.01, max_value=60.0, value=market["odds_d"], step=0.01, key=f"od{home}{away}")
        odds_a = o3.number_input("Away", min_value=1.01, max_value=60.0, value=market["odds_a"], step=0.01, key=f"oa{home}{away}")
        odds_over = o4.number_input("Over 2.5", min_value=1.01, max_value=20.0, value=market["odds_over"], step=0.01, key=f"oo{home}{away}")
        odds_under = o5.number_input("Under 2.5", min_value=1.01, max_value=20.0, value=market["odds_under"], step=0.01, key=f"ou{home}{away}")

    with action:
        st.write("")
        pressed = st.button("Predict", type="primary", width="stretch")

    if home == away:
        st.warning("Pick two different teams.")
        return

    if pressed:
        try:
            st.session_state["prediction"] = predict_match(
                MatchInput(home, away, odds_h, odds_d, odds_a, odds_over, odds_under)
            )
            st.session_state["pair"] = (home, away)
        except Exception as error:  # noqa: BLE001
            st.error(f"Could not predict this match: {error}")
            return

    prediction = st.session_state.get("prediction")
    if prediction is None or st.session_state.get("pair") != (home, away):
        st.info("Press **Predict** to see the forecast.")
        return

    st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)
    board, side = st.columns([1.1, 0.9], gap="large")

    with board:
        st.markdown(ui.result_card(prediction, home, away), unsafe_allow_html=True)

    with side:
        st.markdown(
            ui.kpis(
                [
                    {"label": "Expected goals", "value": f"{prediction.home_goals:.2f} – {prediction.away_goals:.2f}", "note": "home – away"},
                    {"label": "Both teams to score", "value": prediction.btts_label, "note": f"{prediction.btts_probability * 100:.0f}% probability"},
                    {"label": "Most likely score", "value": f"{prediction.most_likely_score[0]} – {prediction.most_likely_score[1]}", "note": "single scoreline"},
                ],
                cols=1,
            ),
            unsafe_allow_html=True,
        )

    st.markdown(
        ui.section("Score probability", "The highlighted cell is the most likely scoreline for the predicted result."),
        unsafe_allow_html=True,
    )
    st.plotly_chart(
        ui.score_figure(prediction.score_matrix, prediction.outcome_score),
        config=ui.PLOTLY_CONFIG,
        width="stretch",
    )

    st.markdown(
        ui.section("Season form", "Last five matches before the latest game."),
        unsafe_allow_html=True,
    )
    form_table(prediction)


def squads(season: str) -> None:
    st.markdown(
        ui.section("Squads", "Pick a club, then click a player — or use Quick pick."),
        unsafe_allow_html=True,
    )

    club = st.selectbox("Club", teams(season), key=f"club{season}")
    frame = squad(season, club)
    counts = position_counts(season, club)
    goals = team_goals(season, club)

    top = frame.sort_values("goals", ascending=False).iloc[0]
    nations = frame["nationality"].replace("nan", None).nunique()

    st.markdown(
        ui.kpis(
            [
                {"label": "Players", "value": str(len(frame)), "note": season},
                {"label": "Goals", "value": str(goals), "note": "by this squad"},
                {"label": "Top scorer", "value": str(top["player"]), "note": f"{int(top['goals'])} goals", "text": True},
                {"label": "Nationalities", "value": str(nations), "note": "in the squad"},
            ],
            cols=4,
        ),
        unsafe_allow_html=True,
    )

    filters, quick = st.columns([1.15, 0.85], gap="medium")
    with filters:
        position = st.pills("Position", ["All", *POSITIONS], default="All", key=f"pos{season}{club}")

    view = frame if position == "All" else frame[frame["position"] == position]
    view = view.reset_index(drop=True)

    with quick:
        choice = st.selectbox(
            "Quick pick",
            ["—"] + view["player"].tolist(),
            index=0,
            key=f"pick{season}{club}",
        )

    st.markdown(ui.balance(counts), unsafe_allow_html=True)
    st.write("")

    event = st.dataframe(
        view[["number", "player", "position", "goals"]],
        hide_index=True,
        width="stretch",
        height=min(560, 38 * len(view) + 40),
        on_select="rerun",
        selection_mode="single-row",
        column_config={
            "number": st.column_config.NumberColumn("#", width=40),
            "player": st.column_config.TextColumn("Player", width=200),
            "position": st.column_config.TextColumn("Pos", width=55),
            "goals": st.column_config.NumberColumn("Goals", width=60),
        },
    )

    picked = event.selection.rows if event and event.selection else []

    if picked:
        index = picked[0]
    elif choice != "—":
        index = int(view.index[view["player"] == choice][0])
    else:
        st.info("Click a row (or use Quick pick) to open the player card.")
        return

    row = view.iloc[index]
    card, extra = st.columns([1.35, 0.65], gap="large")
    with card:
        st.markdown(ui.player_card(row, club, season), unsafe_allow_html=True)
    with extra:
        mates = frame[(frame["position"] == row["position"]) & (frame["player"] != row["player"])]
        mates = mates.sort_values("goals", ascending=False).head(7)
        if not mates.empty:
            st.markdown(
                ui.section(f"Other {row['position']}s", "The busiest scorers in the same line."),
                unsafe_allow_html=True,
            )
            st.markdown(ui.teammates(mates), unsafe_allow_html=True)


def scorers(season: str) -> None:
    st.markdown(
        ui.section("Top scorers", "League goals in the selected season."),
        unsafe_allow_html=True,
    )
    frame = top_scorers(season)
    if frame.empty:
        st.info("No scorer data for this season.")
        return

    top = frame.iloc[0]
    st.markdown(
        ui.kpis(
            [
                {"label": "Golden boot", "value": top["player"], "note": f"{top['goals']} goals · {top['team']}", "text": True},
                {"label": "Clubs represented", "value": str(frame["team"].nunique()), "note": "in the top list"},
                {"label": "Goals in the list", "value": str(int(frame["goals"].sum())), "note": "league goals"},
            ],
            cols=3,
        ),
        unsafe_allow_html=True,
    )

    st.plotly_chart(ui.scorers_figure(frame), config=ui.PLOTLY_CONFIG, width="stretch")

    st.dataframe(
        frame[["rank", "player", "team", "goals"]].rename(
            columns={"rank": "#", "player": "Player", "team": "Club", "goals": "Goals"}
        ),
        hide_index=True,
        width="stretch",
        height=min(420, 36 * len(frame) + 42),
        column_config={
            "#": st.column_config.NumberColumn("#", width=44),
            "Player": st.column_config.TextColumn("Player", width=180),
            "Club": st.column_config.TextColumn("Club", width=120),
            "Goals": st.column_config.NumberColumn("Goals", width=60),
        },
    )


def main() -> None:
    overview = get_overview()
    st.markdown(ui.hero(overview), unsafe_allow_html=True)

    with st.sidebar:
        st.markdown("### Season")
        season = st.selectbox("Season", seasons(), label_visibility="collapsed")
        st.caption("The match model always uses all eleven seasons. The season switch changes the squads and the scorer table.")
        st.divider()
        st.markdown("**Data**")
        st.caption("Matches: football-data.co.uk\n\nSquads and scorers: Wikipedia")

    tab_predict, tab_squads, tab_scorers = st.tabs(["Predict", "Squads", "Top scorers"])
    with tab_predict:
        st.markdown('<div class="tab-body">', unsafe_allow_html=True)
        predictor()
        st.markdown("</div>", unsafe_allow_html=True)
    with tab_squads:
        st.markdown('<div class="tab-body">', unsafe_allow_html=True)
        squads(season)
        st.markdown("</div>", unsafe_allow_html=True)
    with tab_scorers:
        st.markdown('<div class="tab-body">', unsafe_allow_html=True)
        scorers(season)
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(ui.footer(), unsafe_allow_html=True)


main()
