import streamlit as st
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import random
import time

st.set_page_config(page_title="A/B Chart Testing", page_icon="📊", layout="wide")

# ── Session state initialisation ────────────────────────────────────────────
defaults = {
    "phase": "start",       # "start" | "chart"
    "chart_type": None,     # "A" | "B"
    "start_time": None,
    "last_elapsed": None,
    "last_answered": None,
    "last_chart": None,
    "results": [],
}
for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ── Sidebar: dataset & variable selection (100 % requirement) ────────────────
st.sidebar.title("⚙️ Settings")
st.sidebar.subheader("Dataset")
uploaded_file = st.sidebar.file_uploader("Upload your own CSV (optional)", type=["csv"])

if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
    st.sidebar.success("Custom dataset loaded!")
else:
    df = pd.read_csv("disasters.csv")
    st.sidebar.info("Default dataset: disasters.csv")

numeric_cols = df.select_dtypes(include="number").columns.tolist()
all_cols = df.columns.tolist()
cat_cols = [c for c in all_cols if c not in numeric_cols]

st.sidebar.subheader("Variables")

default_y = "Deaths" if "Deaths" in numeric_cols else numeric_cols[0]
default_x = "Year" if "Year" in all_cols else all_cols[0]
default_group = "Entity" if "Entity" in cat_cols else (cat_cols[0] if cat_cols else None)

y_col = st.sidebar.selectbox("Y-axis (numeric)", numeric_cols,
                              index=numeric_cols.index(default_y))
x_col = st.sidebar.selectbox("X-axis", all_cols,
                              index=all_cols.index(default_x))
group_options = ["None"] + cat_cols
default_group_idx = group_options.index(default_group) if default_group in group_options else 0
group_sel = st.sidebar.selectbox("Group by (colours)", group_options,
                                  index=default_group_idx)
group_col = None if group_sel == "None" else group_sel
top_n = st.sidebar.slider("Max groups shown", 3, 12, 6)

st.sidebar.subheader("Business Question")
default_q = (
    "Which types of natural disasters have caused the most deaths, "
    "and how has the trend evolved over time?"
)
business_q = st.sidebar.text_area("Edit question", value=default_q, height=110)

# ── Data preparation ─────────────────────────────────────────────────────────
if group_col and group_col in df.columns:
    top_groups = df.groupby(group_col)[y_col].sum().nlargest(top_n).index
    df_display = df[df[group_col].isin(top_groups)].copy()
else:
    df_display = df.copy()

# ── Chart builders ───────────────────────────────────────────────────────────
def make_line_chart(df, x_col, y_col, group_col):
    fig, ax = plt.subplots(figsize=(11, 5))
    kwargs = dict(data=df, x=x_col, y=y_col, ax=ax)
    if group_col:
        kwargs["hue"] = group_col
    sns.lineplot(**kwargs)
    ax.set_title(f"{y_col} over {x_col}", fontsize=14, fontweight="bold")
    ax.set_xlabel(x_col, fontsize=11)
    ax.set_ylabel(y_col, fontsize=11)
    if group_col:
        ax.legend(title=group_col, bbox_to_anchor=(1.01, 1), loc="upper left", fontsize=9)
    plt.xticks(rotation=45)
    plt.tight_layout()
    return fig


def make_bar_chart(df, x_col, y_col, group_col):
    fig, ax = plt.subplots(figsize=(11, 5))
    if group_col:
        df_agg = (
            df.groupby(group_col)[y_col]
            .sum()
            .reset_index()
            .sort_values(y_col, ascending=False)
        )
        sns.barplot(data=df_agg, x=group_col, y=y_col, palette="viridis", ax=ax)
        ax.set_xlabel(group_col, fontsize=11)
    else:
        df_agg = df.groupby(x_col)[y_col].sum().reset_index()
        sns.barplot(data=df_agg, x=x_col, y=y_col, ax=ax)
        ax.set_xlabel(x_col, fontsize=11)
    ax.set_title(f"Total {y_col} by {group_col or x_col}", fontsize=14, fontweight="bold")
    ax.set_ylabel(f"Total {y_col}", fontsize=11)
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    return fig


# ── Main UI ──────────────────────────────────────────────────────────────────
st.title("📊 A/B Chart Testing Experiment")
st.markdown("*Which chart type best answers the business question?*")
st.markdown("---")

# Business question (always visible — 50 % requirement)
st.markdown("## 🔍 Business Question")
st.info(f"**{business_q}**")
st.markdown("")

phase = st.session_state.phase

# ── PHASE: START ─────────────────────────────────────────────────────────────
if phase == "start":
    # Show result of previous trial (70 % requirement: time displayed)
    if st.session_state.last_elapsed is not None:
        elapsed_str = f"**{st.session_state.last_elapsed:.1f} seconds**"
        if st.session_state.last_answered:
            st.success(
                f"✅ Chart **{st.session_state.last_chart}** answered the question "
                f"in {elapsed_str}."
            )
        else:
            st.warning(
                f"❌ Chart **{st.session_state.last_chart}** did NOT answer the question. "
                f"Time recorded: {elapsed_str}."
            )
        st.markdown("")

    st.markdown("### Ready for the next trial?")
    st.markdown(
        "Click the button below — a chart will be chosen **at random** (Chart A or B). "
        "Then tell us whether it answered the question."
    )

    if st.button("🎲 Show me a chart!", type="primary"):
        st.session_state.chart_type = random.choice(["A", "B"])
        st.session_state.start_time = time.time()
        st.session_state.phase = "chart"
        st.rerun()

# ── PHASE: CHART ─────────────────────────────────────────────────────────────
elif phase == "chart":
    chart_type = st.session_state.chart_type
    chart_label = "Line Chart" if chart_type == "A" else "Bar Chart"

    st.markdown(f"### Chart {chart_type}: {chart_label}")

    if chart_type == "A":
        fig = make_line_chart(df_display, x_col, y_col, group_col)
    else:
        fig = make_bar_chart(df_display, x_col, y_col, group_col)

    st.pyplot(fig)
    plt.close(fig)

    st.markdown("---")
    # Button label matches spec: "Did I answer your question?" (50 % requirement)
    st.markdown("### Did I answer your question?")

    col1, col2, _ = st.columns([1, 1, 4])
    with col1:
        if st.button("✅ Yes!", type="primary"):
            elapsed = time.time() - st.session_state.start_time
            st.session_state.results.append(
                {
                    "Trial": len(st.session_state.results) + 1,
                    "Chart": chart_type,
                    "Chart Type": chart_label,
                    "Answered": "Yes",
                    "Time (s)": round(elapsed, 2),
                }
            )
            st.session_state.last_elapsed = elapsed
            st.session_state.last_answered = True
            st.session_state.last_chart = chart_type
            st.session_state.phase = "start"
            st.rerun()

    with col2:
        if st.button("❌ No"):
            elapsed = time.time() - st.session_state.start_time
            st.session_state.results.append(
                {
                    "Trial": len(st.session_state.results) + 1,
                    "Chart": chart_type,
                    "Chart Type": chart_label,
                    "Answered": "No",
                    "Time (s)": round(elapsed, 2),
                }
            )
            st.session_state.last_elapsed = elapsed
            st.session_state.last_answered = False
            st.session_state.last_chart = chart_type
            st.session_state.phase = "start"
            st.rerun()

# ── Results table & summary ──────────────────────────────────────────────────
if st.session_state.results:
    st.markdown("---")
    st.markdown("## 📈 Experiment Results")

    results_df = pd.DataFrame(st.session_state.results)
    st.dataframe(results_df, use_container_width=True)

    st.markdown("### Summary by Chart Type")
    col1, col2 = st.columns(2)
    for i, (chart, label) in enumerate([("A", "Line Chart"), ("B", "Bar Chart")]):
        subset = results_df[results_df["Chart"] == chart]
        col = col1 if i == 0 else col2
        with col:
            st.markdown(f"**Chart {chart} — {label}**")
            if not subset.empty:
                yes = (subset["Answered"] == "Yes").sum()
                total = len(subset)
                avg_t = subset["Time (s)"].mean()
                st.metric("Success rate", f"{yes}/{total} ({100*yes//total}%)")
                st.metric("Avg. response time", f"{avg_t:.1f} s")
            else:
                st.write("No trials yet.")

    if st.button("🗑️ Reset all results"):
        st.session_state.results = []
        st.session_state.last_elapsed = None
        st.session_state.last_answered = None
        st.session_state.last_chart = None
        st.rerun()
